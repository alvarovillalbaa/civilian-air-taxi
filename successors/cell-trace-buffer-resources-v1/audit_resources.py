"""Check the resource census and rebuild selected certificates with exact flows."""

from bisect import bisect_left, bisect_right
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import accumulate, product
from math import ceil, floor

from run_resources import IDENTITY, MODEL, admit, arguments, bind, encode, ideal, recorded, require, summarize
from audit_energy_buffer import itineraries, measured, record

WITNESSES = {26, 874, 876, 1178}


def bounds(pair):
    return len(pair) == 2 and 0 <= pair[0] <= pair[1]


def source_table(binding):
    _, _, _, spec, files, (cutoff, bias, _, _) = binding
    records = {}
    mass = Q(str(spec["models"][MODEL]["listed_mass_kg"]))
    for key, raw in ideal.parent.selected_traces(spec | {"label_rates_c": [1, 2, 3]}, files).items():
        for sign in (-1, 1):
            _, scan = record([r[:3] for r in raw], mass, cutoff, sign*bias)
            energy = measured(raw, mass, sign*bias)
            times = tuple(r[0]-raw[0][0] for r in raw)
            volts = tuple(r[1]+sign*bias for r in raw)
            currents = tuple(r[2]/mass for r in raw)
            records[key, sign] = interval_reader(times, volts, currents, cache(scan), energy)
    return records


def interval_reader(times, volts, currents, minimum, energy):
    @cache
    def interval(a, b):
        first, last = bisect_right(times, a)-1, bisect_left(times, b)
        vmax = max(volts[i] for i in range(first, last+1))
        imax = max(currents[i] for i in range(first, last+1))
        return minimum(a, b), vmax*imax, energy(b)-energy(a)
    return minimum, interval


def displacement(path):
    """Largest stock shortfall from start and largest drop across any interval."""
    minimum = min(accumulate(path, initial=0))
    need = largest = 0
    for change in reversed(path):
        need = max(0, need-change)
        largest = max(largest, need)
    return -minimum, largest


def flow_enclosure(pmin, pmax, work, dt, charge, discharge, cap):
    def transform(power):
        if power < 0:
            return power/discharge
        return power*charge if cap is None else min(power, cap)*charge

    changes = (0,) if cap is None else (0, cap)
    if not any(pmin < c < pmax for c in changes):
        value = transform(work/dt)*dt
        return floor(value*1000), ceil(value*1000)
    return floor(transform(pmin)*dt*1000), ceil(transform(pmax)*dt*1000)


def reconstruct(data, profile, design, expected, shift, label, plan, binding, records, counts):
    config, _, _, spec, _, _ = binding
    segments = [(name, *(Q.from_float(float.fromhex(v)) for v in raw)) for name, *raw in profile["segments"]]
    active_segments = [segment for segment in segments if segment[-1]]
    labels, a, b, c, durations = zip(*active_segments, strict=True)
    paths = itineraries(labels, durations, plan["grid_s"])
    temp, mode, comparator = label.split("/")
    d = design["budgets"]["0"][f"both/{temp}/{mode}"][comparator]["3"]
    root = Q(d["root_mass_witness"], config["root_mass_ticks_per_unit"])
    active = (root*root-Q(data["dry_kg"]))*Q(config["active_cell_mass_fraction"])
    demand = [x*root**3+y*root**2+z for x, y, z in zip(a, b, c, strict=True)]
    rate = d["trace_choice"][-1]
    if comparator == "all_cells":
        selected = [records[(MODEL, cell, int(temp), rate), -1] for cell in spec["cells"]]
    else:
        selected = [records[(MODEL, d["trace_choice"][0], int(temp), rate), 1]]
    evidence = []
    for (scan, source), (holds, cells) in product(selected, paths):
        cheapest = [(j, scan(a+shift, b+shift)*active) for a, b, j in holds]
        slots = [(j, b-a, *(v*active for v in source(a+shift, b+shift))) for a, b, j in cells]
        evidence.append((cheapest, slots))
        counts["independent_specimen_orders"] += 1
    for target in expected["targets"].values():
        loads = [w*Q(target["load_bp"], 10000) for w in demand]
        needed = max(Q(0), *(loads[j]-p for extrema, _ in evidence for j, p in extrema))
        quoted = target["discharge_W"]
        require(quoted[0] <= needed <= quoted[1], "independently enclosed converter rating")
        for arm, (c, d, ratio) in plan["arms"].items():
            cap = None if ratio is None else floor(max(demand)*ratio/100)
            ref_prefix = [0, 0]
            ref_deficit = [0, 0]
            for _, cells in evidence:
                changes = [flow_enclosure(p-loads[j], q-loads[j], e-dt*loads[j], dt, Q(c, 20), Q(d, 20), cap)
                           for j, dt, p, q, e in cells]
                for k, path in enumerate(zip(*changes, strict=True)):
                    prefix, drawdown = displacement(path)
                    ref_prefix[k] = max(ref_prefix[k], prefix)
                    ref_deficit[k] = max(ref_deficit[k], drawdown)
                counts["independent_flow_cells"] += len(changes)
            card = target["arms"][arm]
            lo, hi = card["empty_prefix_deficit_J"]
            require(lo*1000 <= ref_prefix[0] <= ref_prefix[1] <= hi*1000, "independently enclosed empty prefix")
            if card["capacity_J"] is not None:
                lo, hi = card["capacity_J"]
                require(lo*1000 <= ref_deficit[0] <= ref_deficit[1] <= hi*1000, "independently enclosed storage capacity")
            counts["independent_resource_certificates"] += 1


def audit(inputs, marker, result):
    plan, (_, binding, designs), archive = inputs
    require(all(result[k] == v for k, v in marker.items()), "same frozen identity")
    records = source_table(binding)
    counts = Counter()
    for (data, _, profile), design, old, actual in zip(binding[1], designs["rows"], archive["rows"],
                                                      result["rows"], strict=True):
        require(all(data[key] == old[key] == actual[key] for key in IDENTITY), "identical cohort order")
        require(actual["offsets"].keys() == old["offsets"].keys(), "identical offsets")
        counts["windows"] += 1
        for shift, panels in old["offsets"].items():
            require(actual["offsets"][shift].keys() == panels.keys(), "identical cohort categories")
            for label, parent in panels.items():
                case = actual["offsets"][shift][label]
                counts["panels"] += 1
                require(case["status"] == parent["status"], "preserved horizon status")
                if parent["status"] != "eligible":
                    require(case == parent, "retained refusal details")
                    continue
                counts["eligible"] += 1
                for percent in plan["recovered_gain_percent"]:
                    lo, hi = parent["power_bp"][1], parent["buffer_bp"][0]
                    target = case["targets"][str(percent)]
                    require(target["load_bp"] == floor((hi*percent+lo*(100-percent))/Q(100)), "frozen target")
                    power = target["discharge_W"]
                    require(bounds(power) and power[1]-power[0] <= 2, "discharge-power rounding")
                    require(target["arms"].keys() == plan["arms"].keys(), "all declared arms")
                    previous = 0
                    for arm in ("ideal", "losses", "losses_limited_charge"):
                        outcome = target["arms"][arm]
                        prefix, capacity = outcome["empty_prefix_deficit_J"], outcome["capacity_J"]
                        expected = "prefix_failure" if prefix[0] else "indeterminate"
                        if arm == "ideal" or not prefix[1]:
                            expected = "feasible"
                        require(bounds(prefix) and previous <= prefix[1] and outcome["status"] == expected,
                                "prefix classification and nested arms")
                        if expected == "feasible":
                            require(prefix[0] == 0 and bounds(capacity), "valid finite capacity")
                        else:
                            require(capacity is None, "capacity withheld when empty prefix is unresolved")
                        previous = prefix[0]
                        counts["resource_certificates"] += 1
                if data["parent_index"] in WITNESSES:
                    reconstruct(data, profile, design, case, int(shift), label, plan, binding, records, counts)
    require(counts["eligible"] == 2544 and counts["windows"] == 253, "complete frozen census")
    require(result["summary"] == summarize(result["rows"]), "matches aggregation")
    return {"study": marker["study"], "status": "PASS", "counts": dict(counts)}


if __name__ == "__main__":
    args = arguments()
    inputs, method = bind(args.producer_root)
    marker = admit(method, args.freeze_sha256)
    result = recorded(marker, args.study_sha256)
    report = audit(inputs, marker, result) | {"freeze_sha256": args.freeze_sha256, "study_sha256": args.study_sha256}
    print(encode(report).decode(), end="")
