"""Refine timing brackets on a finer stock mesh for the widest cases."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from math import ceil, floor
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.with_name("cell-trace-string-timing-v1")))
import run_timing as parent
from run_timing import TICKS, allocation, digest, encode, ideal, read, require, save
from audit_timing import at_time
from audit_resources import source_table

FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("README.md", "protocol.json", "run_refinement.py")


def bind(producer):
    plan = read(HERE / "protocol.json")
    require(plan["flow_units_per_SI"] == 1000 and plan["integration_step_s"] == 1, "registered precise stock mesh")
    original, inputs, common, method = parent.bind(producer)
    marker = parent.admit(method, plan["parent_timing_freeze_sha256"])
    saved = parent.recorded(marker, plan["parent_timing_study_sha256"])
    selected = {tuple(r["case"]): r for r in saved["rows"]
                if r["excluded"] and Q(r["feasible"]["s"]) - Q(r["excluded"]["s"]) > 1}
    require(len(selected) == plan["cases"], "full wider-bracket set")
    freeze = {"study": plan["study"], "files_sha256": {k: digest(HERE / k) for k in FILES}}
    return plan, original, inputs, common, selected, freeze


def census(plan, original, inputs, common, selected):
    for key, physics, witness, _ in parent.panels(original, inputs, common, Counter()):
        if tuple(key) in selected:
            yield key, physics[:-1] + (physics[-1] | {"grid_s": plan["integration_step_s"]},), witness, selected[tuple(key)]


def bracket(paths, bounds, scale, capacity, output):
    states = {}

    def status(tick):
        if tick not in states:
            prefixes, drops, work = [0, 0], [0, 0], Q(0)
            for path in paths:
                low, high, power = path.at(Q(tick, scale))
                prefixes = list(map(max, zip(prefixes, (-high[1], -low[1]), strict=True)))
                drops = list(map(max, zip(drops, (high[3], low[3]), strict=True)))
                work = max(work, power)
            causes = (["power"] if work > output else []) + (["prefix"] if prefixes[0] else []) + (["capacity"] if drops[0] > capacity else [])
            feasible = not causes and prefixes[1] == 0 and drops[1] <= capacity
            states[tick] = {"tick": tick, "status": "excluded" if causes else "feasible" if feasible else "open",
                            "exclusions": causes, "prefix_mJ": prefixes, "drawdown_mJ": drops, "discharge_W": work}
        return states[tick]["status"]

    lo, hi = bounds
    require(status(lo) == "excluded" and status(hi) == "feasible", "fine mesh preserves both archived proof endpoints")
    for target in ("excluded", "feasible"):
        left, right = lo, hi
        while right - left > 1:
            middle = (left + right) // 2
            verdict = status(middle)
            if verdict == "excluded" or (target == "feasible" and verdict == "open"):
                left = middle
            else:
                right = middle
    a = max(t for t in states if states[t]["status"] == "excluded")
    b = min(t for t in states if states[t]["status"] == "feasible")
    require(a < b, "nested disconnection times")
    return states[a], states[b]


def evaluate(plan, original, inputs, common, selected, marker):
    sources_by_ref = allocation.source_waves(parent.prior.binding_from(inputs))
    scale, units, series = plan["event_ticks_per_second"], plan["flow_units_per_SI"], original["fixed_series"]
    rows = []
    for key, physics, witness, old in census(plan, original, inputs, common, selected):
        names, durations, watts, sources, _, cell, _, _, targets, ratings, kernel = physics
        p, mass = witness["parallel"], Q(witness["buffer_kg"])
        device = ratings[original["rating"]]
        loads = [p * Q(targets["50"]["load_bp"], TICKS) for p in watts]
        demand = loads, [(floor(w * units), ceil(w * units)) for w in loads]
        c, d, cap = kernel["arms"]["losses_limited_charge"]
        charging = floor(max(watts) * cap / 100) * units, c, d
        paths = []
        for source, order in product(sources, ideal.layouts(names, durations, kernel["grid_s"])):
            slots = [(j, a, b) for j, block in order for a, b in block]
            paths.append(parent.Path(sources_by_ref[source], key[1], slots, series * p, series * (p - 1), cell, demand, charging, units))
        limits = [Q(old[k]["s"]) * scale for k in ("excluded", "feasible")]
        require(all(t.denominator == 1 for t in limits), "archived comparison ends lie on the refinement grid")
        a, b = bracket(paths, list(map(int, limits)), scale, device["usable_Wh_per_kg"] * 3600 * mass * units,
                       device["output_W_per_kg"] * mass)
        rows.append({"case": key, "excluded": a, "feasible": b})
    require(len(rows) == len(selected), "complete refinement cohort")
    return marker | {"ticks_per_second": scale, "rows": rows}


def audit(plan, original, inputs, common, selected, saved, marker):
    require(all(saved[k] == v for k, v in marker.items()) and saved["ticks_per_second"] == plan["event_ticks_per_second"], "bound study identity")
    records = source_table(parent.prior.binding_from(inputs))
    scale = plan["event_ticks_per_second"]
    counts = Counter()
    for (key, physics, w, old), row in zip(census(plan, original, inputs, common, selected), saved["rows"], strict=True):
        a, b = (Q(row[k]["tick"], scale) for k in ("excluded", "feasible"))
        require(row["case"] == key and Q(old["excluded"]["s"]) <= a < b <= Q(old["feasible"]["s"]), "nested archived brackets")
        for name, t in (("excluded", a), ("feasible", b)):
            item = row[name]
            peak, values, fails, passes = at_time(physics, key, w["parallel"], original["fixed_series"],
                                                 physics[9][original["rating"]], Q(w["buffer_kg"]), t, records, counts)
            require(peak == Q(item["discharge_W"]) and item["prefix_mJ"][0] <= values[0] <= values[1] <= item["prefix_mJ"][1]
                    and item["drawdown_mJ"][0] <= values[2] <= values[3] <= item["drawdown_mJ"][1], "independent fine stock enclosure")
            require(item["status"] == name and (passes if name == "feasible" else fails and set(item["exclusions"]) <= fails),
                    "independent endpoint proof")
            counts["endpoints_verified"] += 1
        counts["within_one_second"] += int(b - a <= 1)
        counts["within_one_tenth_second"] += int(b - a <= Q(1, 10))
        counts["cases_verified"] += 1
    require(counts["cases_verified"] == plan["cases"], "complete refinement audit")
    return {"status": "PASS", "counts": counts}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    parser.add_argument("--producer-root", type=Path, required=True)
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--study-sha256")
    args = parser.parse_args()
    plan, original, inputs, common, selected, freeze = bind(args.producer_root)
    if args.action == "seal":
        save(FREEZE, encode(freeze))
        print(digest(FREEZE))
        raise SystemExit(0)
    require(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == freeze, "externally pinned refinement method")
    marker = {"study": plan["study"], "freeze_sha256": args.freeze_sha256, "parent_timing_study_sha256": plan["parent_timing_study_sha256"]}
    path = OUT / "study.json"
    state = (plan, original, inputs, common, selected)
    if args.action == "capture":
        OUT.mkdir()
        save(OUT / "first-attempt.json", encode(marker))
        save(path, encode(evaluate(*state, marker)))
        print(digest(path))
    else:
        require(read(OUT / "first-attempt.json") == marker and digest(path) == args.study_sha256, "pinned refinement capture")
        if args.action == "replay":
            require(encode(evaluate(*state, marker)) == path.read_bytes(), "byte-identical fine-mesh replay")
            print(args.study_sha256)
        else:
            report = audit(*state, read(path), marker)
            print(encode(report | {"study_sha256": args.study_sha256, "freeze_sha256": args.freeze_sha256}).decode(), end="")
