"""Enclose the event stock retention needed by fixed precharge witnesses."""

import argparse
from bisect import bisect_right
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
RECEIPT = OWNER / "docs/results/2026/12-02/cell-trace-buffer-precharge-verification.json"
PRECHARGE = HERE.with_name("cell-trace-buffer-precharge-v1")
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"
FILES = ("protocol.json", "README.md", "run_event_reserve.py", "audit_event_reserve.py")

sys.path.insert(0, str(PRECHARGE))
import run_buffer_precharge as precharge
from run_buffer_precharge import allocation, digest, encode, read, require, save, timing


def bind(producer):
    plan = read(HERE / "protocol.json")
    receipt_pin = plan["precharge_receipt_sha256"]
    require(digest(RECEIPT) == receipt_pin, "pinned precharge verification")
    evidence = read(RECEIPT)
    owners = {OWNER.name: OWNER, "storage-density": producer}
    require(evidence["status"] == "PASS", "verified parent sensitivity")
    for path, expected in evidence["files_sha256"].items():
        repo, *name = Path(path).parts
        root = owners[repo].resolve()
        source = root.joinpath(*name)
        require(source.resolve() == source and source.is_relative_to(root) and digest(source) == expected,
                f"pinned parent source {path}")
    _, original, inputs, common, old, fine, _ = precharge.bind(producer)
    prior = read(PRECHARGE / "results/study.json")
    require(prior["cohort"] == original["expected"] and prior["freeze_sha256"] == evidence["freeze_sha256"],
            "same parent designs and precharge outcome")
    method = {"study": plan["study"], "precharge_receipt_sha256": receipt_pin,
              "files_sha256": {name: digest(HERE / name) for name in FILES}}
    return (plan, original, inputs, common, old, fine, prior), method


def selected(original, inputs, common, old, fine, prior):
    counts = Counter()
    refined = precharge.reference_rows(fine)
    panel = timing.panels(original, inputs, common, counts)
    selected_count = 0
    for (key, physics, witness, _), base, archived in zip(panel, old["rows"], prior["rows"], strict=True):
        require(key == base["case"] == archived["case"] and witness["parallel"] == base["parallel"]
                and Q(witness["buffer_kg"]) == Q(base["buffer_kg"]), "same fixed nominal design")
        if Q(archived["timing_s"]["10"][1]) != 0:
            continue
        require(Q(archived["timing_s"]["0"][0]) >= 0, "empty-stock exclusion witnessed")
        if tuple(key) in refined:
            physics = physics[:-1] + (physics[-1] | {"grid_s": 1},)
        selected_count += 1
        yield key, physics, witness, archived
    require(counts == original["expected"] and selected_count == 193, "complete selected cohort and inherited roles")


def event_parts(path, at):
    index = bisect_right(path.ends, at)
    before, after = path.prefix[index], path.suffix[index]
    j, left, right = path.slots[index]
    if at != left:
        before = timing.append(before, path.one(j, left, at, path.full))
        after = timing.append(path.one(j, at, right, path.reduced), path.suffix[index+1])
    return before, after


def stock(tape, capacity, opening):
    total, _, peak, _ = tape
    return min(opening+total, capacity+total-peak)


def summarize(plan, rows):
    result = {}
    for label in [*map(str, plan["event_seconds"]), "all_checkpoints"]:
        bounds = [row["event"][label]["minimum_retention"] for row in rows]
        by_fraction = {}
        for value in plan["retained_percent"]:
            q = Q(value, 100)
            counts = dict(feasible=0, excluded=0, open=0)
            for lo, hi in bounds:
                verdict = "feasible" if hi <= q else "excluded" if lo > q else "open"
                counts[verdict] += 1
            by_fraction[str(value)] = counts
        result[label] = {"worst_minimum_retention": list(map(max, zip(*bounds, strict=True))),
                         "coverage": by_fraction}
    return result


def evaluate(plan, original, inputs, common, old, fine, prior, marker):
    rows = []
    waves = allocation.source_waves(timing.prior.binding_from(inputs))
    for key, physics, witness, archived in selected(original, inputs, common, old, fine, prior):
        paths, capacity, output = precharge.assemble(original, key, physics, witness, waves)
        require(capacity == Q(archived["capacity_mJ"]) and output == Q(archived["output_W"]),
                "unchanged buffer capacity and output")
        opening = capacity*Q(plan["opening_percent"], 100)
        events = {}
        for at in plan["event_seconds"]:
            thresholds, arrival, demand = [], [], []
            require(0 <= at < sum(physics[1]), "checkpoint lies inside the mission")
            for path in paths:
                (lower, upper, p), (suffix_lo, suffix_hi, q) = event_parts(path, at)
                minimum, maximum = stock(lower, capacity, opening), stock(upper, capacity, opening)
                required_lo, required_hi = -suffix_hi[1], -suffix_lo[1]
                require(max(p, q) <= output and -lower[1] <= opening and max(lower[3], suffix_lo[3]) <= capacity,
                        "prefix and suffix stay within installed ratings")
                require(0 <= required_lo <= required_hi <= minimum <= maximum <= capacity,
                        "intact retained stock passes the inherited control")
                thresholds.append((required_lo/maximum if required_lo else Q(0),
                                   required_hi/minimum if required_hi else Q(0)))
                arrival.append((minimum, maximum))
                demand.append((required_lo, required_hi))
            events[str(at)] = {
                "minimum_retention": list(map(max, zip(*thresholds, strict=True))),
                "least_arriving_stock_mJ": list(map(min, zip(*arrival, strict=True))),
                "largest_suffix_requirement_mJ": list(map(max, zip(*demand, strict=True))),
                "paths": len(paths),
            }
        require(events["0"]["largest_suffix_requirement_mJ"] == archived["start_resources"]["opening_stock_mJ"],
                "repeat original time-zero opening stock interval")
        events["all_checkpoints"] = {
            "minimum_retention": list(map(max, zip(*(v["minimum_retention"] for v in events.values()), strict=True)))
        }
        rows.append({"case": key, "opening_stock_mJ": opening, "event": events})
    return marker | {"parent_cohort": prior["cohort"], "selected_cases": len(rows),
                     "rows": rows, "summary": summarize(plan, rows)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--producer-root", type=Path, default=OWNER.parent / "storage-density")
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    inputs, method = bind(args.producer_root)
    if args.action == "seal":
        require(not OUT.exists(), "fresh event reserve study")
        save(FREEZE, encode(method))
        print(digest(FREEZE))
        return
    require(digest(FREEZE) == args.freeze_sha256 and read(FREEZE) == method, "pinned event reserve method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        save(first, encode(marker))
        save(result, encode(evaluate(*inputs, marker)))
        print(digest(result))
        return
    require(read(first) == marker and digest(result) == args.study_sha256, "pinned first event reserve outcome")
    if args.action == "replay":
        require(result.read_bytes() == encode(evaluate(*inputs, marker)), "byte-identical event reserve replay")
        print(args.study_sha256)
    else:
        from audit_event_reserve import audit
        proof = audit(*inputs, read(result), marker)
        sys.stdout.buffer.write(encode(proof | marker | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
