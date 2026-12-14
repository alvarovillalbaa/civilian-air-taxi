"""Independently integrate both endpoints of each disconnection bracket."""

from collections import Counter
from fractions import Fraction as Q
from itertools import product
from math import floor

from run_timing import admit, arguments, bind, encode, panels, prior, recorded, require
from audit_energy_buffer import itineraries
from audit_resources import displacement, flow_enclosure, source_table


def at_time(physics, key, installed, series, device, mass, event, records, counts):
    names, durations, watts, sources, _, cell, _, _, targets, _, kernel = physics
    off, load_bp = key[1], targets["50"]["load_bp"]
    loads = [p * Q(load_bp, 10000) for p in watts]
    eta_c, eta_d, ratio = kernel["arms"]["losses_limited_charge"]
    charge, discharge = Q(eta_c, 20), Q(eta_d, 20)
    cap = floor(max(watts) * ratio / 100)
    peak = Q(0)
    need = [0, 0, 0, 0]
    orders = itineraries(names, durations, kernel["grid_s"])
    for source, (_, cells) in product(sources, orders):
        _, interval = records[source]
        flows = []
        for a, b, hold in cells:
            if a < event < b:
                sections = ((a, event, installed), (event, b, installed - 1))
                counts["actual_split_cells"] += 1
            else:
                sections = ((a, b, installed if b <= event else installed - 1),)
            for start, finish, live in sections:
                d, active = loads[hold], live * series * cell
                lower, upper, work = interval(start + off, finish + off)
                low = active * lower - d
                high = active * upper - d
                dt = finish - start
                flows.append(flow_enclosure(low, high, active * work - d * dt, dt, charge, discharge, cap))
                peak = max(peak, -low)
                counts["independent_flow_cells"] += 1
        low, high = zip(*flows, strict=True)
        worst_start, worst_drop = displacement(low)
        best_start, best_drop = displacement(high)
        need = list(map(max, zip(need, (best_start, worst_start, best_drop, worst_drop), strict=True)))
    battery = 3600 * 1000 * device["usable_Wh_per_kg"] * mass
    output = device["output_W_per_kg"] * mass
    failures = {key for key, fails in (("power", peak > output), ("prefix", need[0] > 0), ("capacity", need[2] > battery)) if fails}
    return peak, need, failures, need[1] == 0 and need[3] <= battery and not failures


def audit(plan, inputs, parent, saved, marker):
    require(all(saved[k] == v for k, v in marker.items()), "same registered result")
    records = source_table(prior.binding_from(inputs))
    counts, population, reasons = Counter(), Counter(), Counter()
    by_deadline = {t: plan["expected"]["initially_certified"] for t in (0, 10, 30, 60, 120, 300)}
    latest = Q(0)
    rating, series = plan["rating"], plan["fixed_series"]
    for (key, physics, witness, origin), row in zip(panels(plan, inputs, parent, population), saved["rows"], strict=True):
        h, p, mass = sum(physics[1]), witness["parallel"], Q(witness["buffer_kg"])
        _, _, _, _, pack, _, per_cell, _, _, devices, _ = physics
        require((key, origin, p, mass, h) == (row["case"], row["previous_outage_status"], row["parallel"],
                                             Q(row["buffer_kg"]), Q(row["horizon_s"])) and
                mass == min(pack / 20, pack - series * p * per_cell) and p > 1, "matched fixed nominal witness and retained mass")
        start, finish = row["excluded"], row["feasible"]
        high = Q(finish["s"])
        low = Q(start["s"]) if start else Q(0)
        require(0 <= low <= high <= h and (start is None or low < high) and
                (high == h or high.denominator == 1) and low.denominator == 1, "continuous timing enclosure and reported endpoint grid")
        for item in (start, finish):
            if item is None:
                continue
            peak, resources, fails, passes = at_time(physics, key, p, series, devices[rating], mass, Q(item["s"]), records, counts)
            require(peak == Q(item["discharge_W"]) and item["prefix_mJ"][0] <= resources[0] <= resources[1] <= item["prefix_mJ"][1]
                    and item["drawdown_mJ"][0] <= resources[2] <= resources[3] <= item["drawdown_mJ"][1], "independent continuous-flow envelope")
            if item is finish:
                require(item["status"] == "feasible" and passes and not item["exclusions"], "independently certified feasible event time")
                counts["feasible_endpoints"] += 1
            else:
                require(item["status"] == "excluded" and item["exclusions"] and set(item["exclusions"]) <= fails,
                        "independently certified excluded event time")
                counts["excluded_endpoints"] += 1
                reasons.update(item["exclusions"])
        counts["width_at_most_one_second"] += int(high - low <= 1)
        for t in by_deadline:
            by_deadline[t] += int(high <= t)
        latest = max(latest, high)
        counts["brackets_verified"] += 1
    require(population == saved["cohort"] == plan["expected"], "full certified and undetermined denominators")
    summary = saved["summary"]
    require(summary["certified_at_or_before_s"] == {str(t): n for t, n in by_deadline.items()} and
            summary["width_at_most_one_second"] == counts["width_at_most_one_second"] and
            Q(summary["maximum_upper_s"]) == latest and summary["last_exclusion_reasons"] == reasons,
            "independent summary arithmetic")
    return {"status": "PASS", "cohort": population, "counts": counts}


if __name__ == "__main__":
    args = arguments()
    plan, inputs, parent, method = bind(args.producer_root)
    marker = admit(method, args.freeze_sha256)
    result = audit(plan, inputs, parent, recorded(marker, args.study_sha256), marker)
    print(encode(result | {"freeze_sha256": args.freeze_sha256, "study_sha256": args.study_sha256}).decode(), end="")
