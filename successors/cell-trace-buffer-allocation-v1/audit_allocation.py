"""Validate continuous exclusions and reconstruct sampled allocation witnesses."""

from collections import Counter
from fractions import Fraction as Q
from itertools import product
from math import floor

from run_allocation import LIMIT, TICKS, admit, arguments, bind, comparisons, encode, recorded, require
from audit_resources import bounds, displacement, flow_enclosure, source_table
from audit_energy_buffer import itineraries


def loads(comparison):
    return [w*Q(comparison.load_bp, 10000) for w in comparison.watts]


def boundary(comparison, paths, records):
    offset = comparison.key[1]
    minima = [None for _ in comparison.watts]
    for key, (holds, _) in product(comparison.sources, paths):
        scan, _ = records[key]
        for a, b, j in holds:
            value = comparison.active*scan(offset+a, offset+b)
            minima[j] = value if minima[j] is None else min(minima[j], value)
    required_power = comparison.rating["output_W_per_kg"]*comparison.mass
    starts, ends = [Q(0)], [Q(LIMIT)]
    for power, demand in zip(minima, loads(comparison), strict=True):
        gradient = (required_power-power)/TICKS
        deficit = demand-power
        if not gradient:
            if deficit > 0:
                return None
            continue
        (starts if gradient > 0 else ends).append(deficit/gradient)
    left, right = max(starts), min(ends)
    return [left, right] if left <= right else None


def covered(interval, pieces):
    a, b = interval
    cursor = a
    for left, right in sorted(pieces):
        if left <= cursor <= right:
            cursor = right
            if cursor >= b:
                return True
    return False


def energy_cost(comparison):
    return comparison.mass*Q(comparison.rating["usable_Wh_per_kg"]*3600, TICKS)


def decisions(row, initial, probes, rate, resolution):
    rejected = []
    undecided = []
    for start, stop, reason in row["rejected"]:
        a, b = Q(start), Q(stop)
        require(a <= b and any(l <= a <= b <= r for l, r in initial), "rejected interval lies inside search domain")
        data = probes[a]
        prefix = data["empty_prefix_deficit_J"][0]
        storage = data["drawdown_J"][0]
        expect = "prefix" if prefix > 0 else "capacity" if storage > rate*b else None
        require(reason == expect, "every exclusion has an endpoint proof")
        rejected.append((a, b))
    for start, stop in row["unresolved"]:
        a, b = Q(start), Q(stop)
        require(a in probes and b in probes and 0 <= b-a <= resolution
                and any(l <= a <= b <= r for l, r in initial), "bounded unresolved leaf")
        undecided.append((a, b))
    if row["status"] == "feasible":
        lower, witness = map(Q, row["minimum_allocation_bp"])
        require(any(a <= lower <= b for a, b in initial) and any(a <= witness <= b for a, b in initial)
                and lower <= witness, "witness inside exact power and mass bounds")
        observation = probes[witness]
        require(observation["empty_prefix_deficit_J"][1] == 0 and observation["drawdown_J"][1] <= rate*witness,
                "witness works from empty and respects capacity")
        require(lower == min((a for a, _ in undecided), default=witness), "earliest unresolved contribution to minimum")
        before = [(a, min(b, lower)) for a, b in initial if a < lower]
        require(all(covered(span, rejected) for span in before), "no unaccounted smaller allocation")
    else:
        require(row["minimum_allocation_bp"] is None
                and row["status"] == ("indeterminate" if undecided else "excluded"), "record follows proof")
        require(all(covered(span, rejected+undecided) for span in initial), "whole possible mass set is accounted for")


def audit_case(comparison, row, paths, records, resolution):
    require(row["key"] == list(comparison.key) and row["load_bp"] == comparison.load_bp, "same comparison key and target")
    power = boundary(comparison, paths, records)
    declared = row["power_bp"]
    require((None if declared is None else list(map(Q, declared))) == power, "exact continuous converter interval")
    maximum = Q(LIMIT)
    if comparison.ideal_upper_bp < TICKS:
        maximum = min(maximum, TICKS*(1-Q(comparison.load_bp, comparison.ideal_upper_bp)))
    require(Q(row["ideal_mass_max_bp"]) == maximum, "inherited lossless upper threshold")
    initial = []
    if power is not None:
        for a, b in comparison.parent_intervals:
            overlap = max(a, power[0]), min(b, power[1], maximum)
            if overlap[0] <= overlap[1]:
                initial.append(overlap)
    require([tuple(map(Q, span)) for span in row["initial_intervals"]] == initial, "exact clipping to necessary interval")
    observations = {Q(x): values for x, values in row["probes"]}
    require(len(observations) == len(row["probes"]), "unique probes")
    for mass, node in observations.items():
        require(any(a <= mass <= b for a, b in initial) and
                all(bounds(node[k]) for k in ("empty_prefix_deficit_J", "drawdown_J", "discharge_W")),
                "well formed resource envelope")
    decisions(row, initial, observations, energy_cost(comparison), resolution)


def integration_check(comparison, paths, records, bp, reported):
    load = loads(comparison)
    cap = floor(max(comparison.watts)/10)
    scale = comparison.active*(1-bp/TICKS)
    offset = comparison.key[1]
    least, greatest = [0, 0], [0, 0]
    cells = 0
    for key, (_, periods) in product(comparison.sources, paths):
        _, source = records[key]
        flows = []
        for a, b, j in periods:
            p, q, e = source(offset+a, offset+b)
            dt = b-a
            flows.append(flow_enclosure(p*scale-load[j], q*scale-load[j],
                         e*scale-dt*load[j], dt, Q(19, 20), Q(19, 20), cap))
        low, high = zip(*flows, strict=True)
        for k, tape in enumerate((high, low)):
            deficit, drawdown = displacement(tape)
            least[k] = max(least[k], deficit)
            greatest[k] = max(greatest[k], drawdown)
        cells += len(flows)
    for key, numbers in (("empty_prefix_deficit_J", least), ("drawdown_J", greatest)):
        lo, hi = reported[key]
        require(lo*1000 <= numbers[0] <= numbers[1] <= hi*1000, "independent displaced-flow enclosure")
    return cells


def audit(inputs, marker, study):
    plan, (_, (kernel, (_, binding, _), _), _), _ = inputs
    records = source_table(binding)
    samples = {}
    summary = {}
    counts = Counter()
    require(all(study[k] == v for k, v in marker.items()), "retained study identity")
    for comparison, row in zip(comparisons(inputs), study["rows"], strict=True):
        paths = itineraries(comparison.names, comparison.durations, kernel["grid_s"])
        audit_case(comparison, row, paths, records, plan["minimum_interval_width_bp"])
        counts["comparisons"] += 1
        counts["resource_probes"] += len(row["probes"])
        counts["continuous_exclusions"] += len(row["rejected"])
        counts["unresolved_leaves"] += len(row["unresolved"])
        target, rating = comparison.key[-2:]
        group = summary.setdefault(target, {}).setdefault(rating, Counter())
        group[row["status"]] += 1
        group["probes"] += len(row["probes"])
        group["excluded_without_probes"] += row["status"] == "excluded" and not row["initial_intervals"]
        if row["probes"]:
            key = (target, rating, row["status"])
            record = (comparison, paths, row)
            found = samples.setdefault(key, [record, record])
            found[1] = record
    for first, last in samples.values():
        for comparison, paths, row in (first,) if first is last else (first, last):
            bp = row["minimum_allocation_bp"][1] if row["status"] == "feasible" else row["probes"][0][0]
            cells = integration_check(comparison, paths, records, Q(bp), dict(row["probes"])[bp])
            counts["independent_flow_cells"] += cells
            counts["independent_resource_certificates"] += 1
    require(counts["comparisons"] == plan["expected_indeterminate_comparisons"], "complete originally open cohort")
    require(summary == study["summary"], "independent count agreement")
    return {"status": "PASS", "study": marker["study"], "counts": dict(counts)}


if __name__ == "__main__":
    args = arguments()
    inputs, method = bind(args.producer_root)
    marker = admit(method, args.freeze_sha256)
    study = recorded(marker, args.study_sha256)
    result = audit(inputs, marker, study) | {"freeze_sha256": args.freeze_sha256, "study_sha256": args.study_sha256}
    print(encode(result).decode(), end="")
