"""Enclose disconnection timing for fixed designs with opening buffer stock."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import product
from math import ceil, floor
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
TIMING = HERE.with_name("cell-trace-string-timing-v1")
REFINED = HERE.with_name("cell-trace-string-timing-v1.1")
RECEIPT = OWNER / "docs/results/2026/11-28/cell-trace-string-timing-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_buffer_precharge.py", "audit_buffer_precharge.py")

sys.path.insert(0, str(TIMING))
import run_timing as timing
from run_timing import Path as StockPath, TICKS, allocation, digest, encode, ideal, read, require, save


def bind(producer):
    plan = read(HERE / "protocol.json")
    receipt_pin = plan["timing_receipt_sha256"]
    require(digest(RECEIPT) == receipt_pin, "pinned timing and refinement receipt")
    receipt = read(RECEIPT)
    require(receipt["status"] == "PASS" and all(digest(OWNER / p) == h for p, h in receipt["files_sha256"].items()),
            "unchanged timing and refinement evidence")
    for path, pin in receipt["producer_source_files_sha256"].items():
        repo, *name = Path(path).parts
        src = producer.joinpath(*name).resolve()
        require(repo == "storage-density" and src.is_relative_to(producer.resolve()) and digest(src) == pin,
                "pinned EN-02 producer traces")
    original, inputs, common, method = timing.bind(producer)
    replays = receipt["audited_exact_replays"]
    old = timing.recorded(timing.admit(method, replays[0]["freeze_sha256"]), replays[0]["study_sha256"])
    fine = read(REFINED / "results/study.json")
    require(old["cohort"] == receipt["cohort"] == original["expected"]
            and fine["parent_timing_study_sha256"] == replays[0]["study_sha256"]
            and digest(REFINED / "results/study.json") == replays[1]["study_sha256"]
            and len(fine["rows"]) == 18, "same cohort and first timing refinements")
    ratios = plan["opening_percent"]
    require(ratios == sorted(set(ratios)) and ratios[0] == 0 and ratios[-1] == 100, "registered opening scenarios")
    freeze = {"study": plan["study"], "timing_receipt_sha256": receipt_pin,
              "files_sha256": {p: digest(HERE / p) for p in FILES}}
    return plan, original, inputs, common, old, fine, freeze


def assemble(plan, key, physics, witness, waves):
    names, durations, watts, sources, _, cell, _, _, targets, ratings, kernel = physics
    units, series, installed = plan["flow_units_per_SI"], plan["fixed_series"], witness["parallel"]
    rating = ratings[plan["rating"]]
    mass = Q(witness["buffer_kg"])
    loads = [p*targets["50"]["load_bp"]/TICKS for p in watts]
    demand = loads, [(floor(w*units), ceil(w*units)) for w in loads]
    c, d, cap_ratio = kernel["arms"]["losses_limited_charge"]
    charging = floor(max(watts)*cap_ratio/100)*units, c, d
    paths = []
    for source, order in product(sources, ideal.layouts(names, durations, kernel["grid_s"])):
        slots = [(j, a, b) for j, intervals in order for a, b in intervals]
        paths.append(StockPath(waves[source], key[1], slots, series*installed, series*(installed-1), cell,
                               demand, charging, units))
    return paths, units*3600*rating["usable_Wh_per_kg"]*mass, rating["output_W_per_kg"]*mass


def resources(paths, event):
    start_lo = start_hi = drop_lo = drop_hi = peak = 0
    for path in paths:
        lower, upper, draw = path.at(event)
        start_lo, start_hi = max(start_lo, -upper[1]), max(start_hi, -lower[1])
        drop_lo, drop_hi = max(drop_lo, upper[3]), max(drop_hi, lower[3])
        peak = max(peak, draw)
    return (start_lo, start_hi), (drop_lo, drop_hi), peak


def verdict(bounds, opening, capacity, output):
    (start_lo, start_hi), (drop_lo, drop_hi), peak = bounds
    if peak > output or start_lo > opening or drop_lo > capacity:
        return "excluded"
    if start_hi <= opening and drop_hi <= capacity:
        return "feasible"
    return "open"


def timing_bounds(check, upper, ticks_per_second):
    """Keep actual failing and passing probes around the continuous threshold."""
    status = check(Q(0))
    if status == "feasible":
        return None, Q(0)
    low, high = 0, ceil(upper*ticks_per_second)
    require(check(upper) == "feasible", "previous feasible event remains admissible")
    while high-low > 1:
        mid = (low+high)//2
        if check(Q(mid, ticks_per_second)) == "feasible":
            high = mid
        else:
            low = mid
    first = min(Q(high, ticks_per_second), upper)
    last = Q(0) if status == "excluded" else None
    low, high = 0, ceil(first*ticks_per_second)
    while high-low > 1:
        mid = (low+high)//2
        if check(Q(mid, ticks_per_second)) == "excluded":
            last, low = Q(mid, ticks_per_second), mid
        else:
            high = mid
    return last, first


def empty_bounds(archive, refinement, horizon):
    old_lo, old_hi = Q(archive["excluded"]["s"]), Q(archive["feasible"]["s"])
    require(0 <= old_lo < old_hi <= horizon, "same archived empty-buffer enclosure")
    if refinement is not None:
        lo, hi = refinement
        require(0 <= old_lo <= lo < hi <= old_hi <= horizon, "include independently refined empty-buffer threshold")
        return lo, hi
    return old_lo, old_hi


def reference_rows(fine):
    ticks = fine["ticks_per_second"]
    return {tuple(row["case"]): tuple(Q(row[k]["tick"], ticks) for k in ("excluded", "feasible")) for row in fine["rows"]}


def summary(plan, rows, cohort):
    zero = {}
    coverage = {}
    for pct in plan["opening_percent"]:
        groups = {}
        for when in plan["event_checkpoints_s"]:
            counts = Counter(feasible=cohort["initially_certified"], excluded=0, open=0)
            for row in rows:
                lo, hi = row["timing_s"][str(pct)]
                label = "feasible" if Q(hi) <= when else "excluded" if lo is not None and when <= Q(lo) else "open"
                counts[label] += 1
            groups[str(when)] = counts
        coverage[str(pct)] = groups
        zero[str(pct)] = groups["0"]["feasible"]

    still_blocked = Counter()
    rescued = []
    for row in rows:
        if Q(row["timing_s"]["100"][1]) == 0:
            rescued.append(row["start_resources"]["opening_stock_mJ"])
        else:
            start = row["start_resources"]
            if start["drawdown_mJ"][0] > Q(row["capacity_mJ"]):
                still_blocked["capacity"] += 1
            if Q(start["discharge_W"]) > Q(row["output_W"]):
                still_blocked["output_power"] += 1
    return {
        "event_coverage": coverage, "certified_at_time_zero": zero,
        "newly_certified_at_time_zero_with_full_buffer": len(rescued),
        "full_buffer_start_exclusions": still_blocked,
        "required_start_stock_for_new_witnesses_Wh": {
            "median": [median(map(Q, side))/3600000 for side in zip(*rescued, strict=True)],
            "maximum": [Q(max(side), 3600000) for side in zip(*rescued, strict=True)],
        } if rescued else None,
    }


def evaluate(plan, original, inputs, common, old, fine, marker):
    waves = allocation.source_waves(timing.prior.binding_from(inputs))
    replacements = reference_rows(fine)
    rows = []
    counts = Counter()
    cohort = timing.panels(original, inputs, common, counts)
    for (key, physics, witness, _), archive in zip(cohort, old["rows"], strict=True):
        require(key == archive["case"] and witness["parallel"] == archive["parallel"]
                and Q(witness["buffer_kg"]) == Q(archive["buffer_kg"]), "same fixed nominal design case")
        horizon = sum(physics[1])
        refine = replacements.get(tuple(key))
        if refine is not None:
            physics = physics[:-1] + (physics[-1] | {"grid_s": 1},)
        paths, capacity, output = assemble(original, key, physics, witness, waves)
        ticks = fine["ticks_per_second"] if refine is not None else original["timing_step_s"]

        @cache
        def proof(time):
            return resources(paths, time)

        start = proof(Q(0))
        lo, limit = empty_bounds(archive, refine, horizon)
        require(verdict(proof(lo), 0, capacity, output) == "excluded"
                and verdict(proof(limit), 0, capacity, output) == "feasible", "repeat both empty-buffer endpoint decisions")
        brackets = {"0": (lo, limit)}
        for pct in plan["opening_percent"][1:]:
            opening = capacity*Q(pct, 100)
            lo, hi = timing_bounds(lambda t: verdict(proof(t), opening, capacity, output), limit, ticks)
            brackets[str(pct)] = (lo, hi)
            limit = hi
        rows.append({"case": key, "capacity_mJ": capacity, "output_W": output, "timing_s": brackets,
                     "start_resources": dict(zip(("opening_stock_mJ", "drawdown_mJ", "discharge_W"), start, strict=True))})
    require(counts == original["expected"], "all fixed nominal and excluded design roles retained")
    return marker | {"cohort": counts, "rows": rows, "summary": summary(plan, rows, counts)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--producer-root", type=Path, default=OWNER.parent / "storage-density")
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind(args.producer_root)
    if args.action == "seal":
        require(not OUT.exists(), "fresh opening buffer study")
        save(FREEZE, encode(method))
        print(digest(FREEZE))
        return
    require(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned opening buffer method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        save(first, encode(marker))
        save(result, encode(evaluate(*inputs, marker)))
        print(digest(result))
        return
    require(read(first) == marker and digest(result) == args.study_sha256, "pinned first opening buffer outcome")
    if args.action == "replay":
        require(result.read_bytes() == encode(evaluate(*inputs, marker)), "byte-identical precharge timing replay")
        print(args.study_sha256)
    else:
        from audit_buffer_precharge import audit
        proof = audit(*inputs, read(result), marker)
        sys.stdout.buffer.write(encode(proof | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
