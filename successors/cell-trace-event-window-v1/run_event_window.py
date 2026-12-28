"""Certify a retention envelope over continuous disconnection times."""

import argparse
from bisect import bisect_right
from collections import Counter
from fractions import Fraction as Q
from itertools import combinations
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
PARENT = HERE.with_name("cell-trace-event-reserve-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/cell-trace-event-reserve-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0, str(PARENT))
import run_event_reserve as parent
from run_event_reserve import allocation, digest, encode, event_parts, precharge, read, require, save, selected, stock, timing
from run_resources import measurements


def bind(producer):
    plan = read(HERE / "protocol.json")
    pin = plan["checkpoint_receipt_sha256"]
    require(digest(RECEIPT) == pin, "pinned checkpoint evidence")
    receipt = read(RECEIPT)
    require(receipt["byte_identical_replay"] and receipt["status"] == receipt["independent_audit"]["status"] == "PASS",
            "verified checkpoint protocol")
    owners = {OWNER.name: OWNER, "storage-density": producer.resolve()}
    for path, expected in receipt["files_sha256"].items():
        repo, *rest = Path(path).parts
        root = owners[repo]
        source = root.joinpath(*rest)
        require(source.is_relative_to(root) and source.resolve() == source and digest(source) == expected,
                "confined pinned checkpoint input")
    inputs, inherited = parent.bind(producer)
    archive = PARENT / "results/study.json"
    require(read(PARENT / "freeze.json") == inherited and digest(PARENT / "freeze.json") == receipt["freeze_sha256"]
            and digest(archive) == receipt["study_sha256"], "pinned checkpoint study")
    freeze = {"study": plan["study"], "checkpoint_receipt_sha256": pin,
              "files_sha256": {p: digest(HERE / p) for p in
                              ("protocol.json", "README.md", "run_event_window.py", "audit_event_window.py")}}
    return plan, inputs, read(archive), freeze


def observe(path, time, capacity, opening):
    (before_lo, before_hi, _), (after_lo, after_hi, _) = event_parts(path, time)
    return (stock(before_lo, capacity, opening), stock(before_hi, capacity, opening), -after_hi[1], -after_lo[1])


def flow_rates(path, j, a, b):
    _, _, pmin, pmax, _ = measurements(path.wave, path.offset, a, b)
    cap, charge, discharge = path.charging
    requested = path.demand[0][j]
    def net(power, cells):
        diff = power*path.cell*cells-requested
        return diff*path.units*Q(20, discharge) if diff < 0 else min(diff*path.units, cap)*Q(charge, 20)
    return net(pmin, path.full), net(pmax, path.full), net(pmin, path.reduced), net(pmax, path.reduced)


def upper_ratio(a0, a1, b0, b1, cap, length, rates):
    """Evaluate the piecewise-linear stock bounds at every possible corner."""
    ul, uh, vl, vh = rates
    available = [(ul, a0), (uh, a1-uh*length), (0, cap), (0, 0)]
    required = [(vh, b0), (vl, b1-vl*length), (0, 0)]
    times = {Q(0), length}
    for lines in (available, required):
        for (u, a), (v, b) in combinations(lines, 2):
            if u != v:
                cross = (b-a)/(u-v)
                if 0 < cross < length:
                    times.add(cross)
    worst = Q(0)
    for t in times:
        e = max(0, min(cap, max(u*t+a for u, a in available[:2])))
        need = max(0, min(u*t+a for u, a in required[:2]))
        if need:
            worst = max(worst, min(Q(1), need/e) if e else Q(1))
    return worst


def enclose(plan, inherited, paths, capacity, opening, output):
    start, stop = map(Q, plan["event_window_s"])
    tolerance = Q(plan["target_retention_width"])
    best, high, witness = Q(0), Q(0), (0, start)
    cuts_by_path = []
    counts = Counter()
    for index, path in enumerate(paths):
        require(start == 0 < stop < path.ends[-1] and -path.suffix[0][0][1] <= opening
                and path.suffix[0][0][3] <= capacity and path.suffix[0][2] <= output, "intact-retention dominance control")
        known = {}

        def measure(time):
            nonlocal best, witness
            if time not in known:
                values = observe(path, time, capacity, opening)
                known[time] = values
                _, high_a, low_b, _ = values
                lower = low_b/high_a if low_b else Q(0)
                if lower > best:
                    best, witness = lower, (index, time)
            return known[time]

        for at in inherited["event_seconds"]:
            measure(Q(at))
        cells = [(j, a, min(b, stop)) for j, a, b in path.slots[:bisect_right(path.ends, stop)+1] if a < stop]
        for _, _, b in cells:
            measure(b)
        extra = []
        stack = [(j, a, b, 0) for j, a, b in reversed(cells)]
        while stack:
            j, a, b, depth = stack.pop()
            lo_a, _, _, hi_b = measure(a)
            lo_c, _, _, hi_d = measure(b)
            bound = upper_ratio(lo_a, lo_c, hi_b, hi_d, capacity, b-a, flow_rates(path, j, a, b))
            if bound > best+tolerance and depth < plan["maximum_depth_per_cell"]:
                mid = (a+b)/2
                measure(mid)
                extra.append(mid)
                stack.extend(((j, mid, b, depth+1), (j, a, mid, depth+1)))
            else:
                high = max(high, bound)
                counts["leaves"] += 1
        cuts_by_path.append(sorted(extra))
        counts["base_cells"] += len(cells)
        counts["point_observations"] += len(known)
    require(best <= high <= 1, "ordered continuous retention enclosure")
    return {"minimum_retention": [best, high], "lower_witness": list(witness), "splits_s_by_path": cuts_by_path,
            "width_target_met": high-best <= tolerance, "counts": dict(counts)}


def summarize(inherited, rows):
    classes = {}
    for pct in inherited["retained_percent"]:
        q = Q(pct, 100)
        counts = dict(feasible=0, excluded=0, open=0)
        for row in rows:
            lo, hi = map(Q, row["minimum_retention"])
            counts["feasible" if hi <= q else "excluded" if lo > q else "open"] += 1
        classes[str(pct)] = counts
    bounds = [tuple(map(Q, row["minimum_retention"])) for row in rows]
    return {"coverage": classes, "worst_minimum_retention": list(map(max, zip(*bounds, strict=True))),
            "wider_than_target": sum(not row["width_target_met"] for row in rows),
            "proved_stricter_than_checkpoints": sum(lo > Q(row["checkpoint_minimum_retention"][1])
                                                   for row, (lo, _) in zip(rows, bounds, strict=True))}


def evaluate(plan, inputs, archive, marker):
    inherited, original, sources, common, old, fine, prior = inputs
    waves = allocation.source_waves(timing.prior.binding_from(sources))
    rows = []
    for (key, physics, witness, checked), row in zip(selected(original, sources, common, old, fine, prior),
                                                    archive["rows"], strict=True):
        require(key == row["case"], "same checkpoint case")
        paths, capacity, output = precharge.assemble(original, key, physics, witness, waves)
        opening = capacity*Q(inherited["opening_percent"], 100)
        require(opening == Q(row["opening_stock_mJ"]) and capacity == Q(checked["capacity_mJ"]), "same opening stock")
        evidence = enclose(plan, inherited, paths, capacity, opening, output)
        refs = row["event"]["all_checkpoints"]["minimum_retention"]
        require(evidence["minimum_retention"][0] >= Q(refs[0]), "preserved checkpoint lower witnesses")
        rows.append({"case": key, "checkpoint_minimum_retention": refs} | evidence)
    return marker | {"event_window_s": plan["event_window_s"], "selected_cases": len(rows),
                     "rows": rows, "summary": summarize(inherited, rows)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("seal", "capture", "replay", "audit"))
    cli.add_argument("--producer-root", type=Path, default=OWNER.parent / "storage-density")
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs, method = bind(args.producer_root)
    if args.action == "seal":
        require(not OUT.exists(), "fresh continuous event study")
        save(FREEZE, encode(method))
        print(digest(FREEZE))
        return
    require(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256, "pinned continuous event method")
    marker = {"study": method["study"], "freeze_sha256": args.freeze_sha256}
    first, result = OUT / "first-attempt.json", OUT / "study.json"
    if args.action == "capture":
        OUT.mkdir()
        save(first, encode(marker))
        save(result, encode(evaluate(*inputs, marker)))
        print(digest(result))
        return
    require(read(first) == marker and digest(result) == args.study_sha256, "pinned continuous event outcome")
    if args.action == "replay":
        require(result.read_bytes() == encode(evaluate(*inputs, marker)), "byte-identical continuous event replay")
        print(args.study_sha256)
    else:
        from audit_event_window import audit
        proof = audit(*inputs, read(result), marker)
        sys.stdout.buffer.write(encode(proof | {"study_sha256": args.study_sha256}))


if __name__ == "__main__":
    main()
