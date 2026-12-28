"""Audit stored certificates using independent order and integral reconstruction."""

from bisect import bisect_left, bisect_right
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import accumulate, pairwise, permutations, product
from math import ceil, floor

from run_energy_buffer import COMPARATORS, IDENTITY, MODEL, MODES, admit, arguments, bind, encode, parent, recorded, require, summarize
from audit_partial_order import first_at_surface, record


def measured(trace, mass, bias):
    t0 = trace[0][0]
    times, volts, amps = zip(*((t-t0, v+bias, i) for t, v, i, _ in trace))

    def work(a, b, v, w, i, j):
        # Simpson integration of the quadratic product at left, middle and right.
        return (b-a)*(v*i+(v+w)*(i+j)+w*j)/(6*mass)

    cumulative = tuple(accumulate(
        (work(a, b, v, w, i, j)
         for (a, b), (v, w), (i, j) in zip(pairwise(times), pairwise(volts), pairwise(amps), strict=True)),
        initial=Q(0),
    ))

    @cache
    def energy(t):
        j = bisect_left(times, t)
        if t == times[j]:
            return cumulative[j]
        a, b = times[j-1:j+1]
        v, w = volts[j-1:j+1]
        i, k = amps[j-1:j+1]
        v_at = ((b-t)*v + (t-a)*w)/(b-a)
        i_at = ((b-t)*i + (t-a)*k)/(b-a)
        return cumulative[j-1] + work(a, t, v, v_at, i, i_at)

    return energy


@cache
def itineraries(names, dt, step):
    entries = []
    for order in permutations(range(len(names))):
        labels = [names[j] for j in order]
        if labels[:2] != ["hover", "climb"] or set(labels[-2:]) != {"reserve_cruise", "reserve_hover"}:
            continue
        edges = tuple(accumulate((dt[j] for j in order), initial=Q(0)))
        grid = tuple(map(Q, range(step, ceil(edges[-1]), step)))
        time = tuple(sorted(set(edges + grid)))
        cells = [(a, b, order[bisect_right(edges, a)-1]) for a, b in pairwise(time)]
        holds = [(a, b, j) for (a, b), j in zip(pairwise(edges), order, strict=True)]
        entries.append((holds, cells))
    return entries


def audit(inputs, marker, study):
    plan, binding, archive = inputs
    config, windows, _, spec, files, (cutoff, bias, thermal_bias, surface) = binding
    require(all(study[k] == v for k, v in marker.items()), "frozen study identity")
    mass = Q(str(spec["models"][MODEL]["listed_mass_kg"]))
    waves = {}
    for key, raw in parent.selected_traces(spec | {"label_rates_c": [1, 2, 3]}, files).items():
        for s in (-1, 1):
            stop, scan = record([r[:3] for r in raw], mass, cutoff, s*bias)
            waves[key, s] = (stop, first_at_surface(raw, surface, -s*thermal_bias),
                             cache(scan), measured(raw, mass, s*bias))
    require(len(waves) == 72, "complete independent integration roster")
    counts = Counter()
    unit = config["fraction_ticks_per_unit"]
    for (data, _, profile), old, row in zip(windows, archive["rows"], study["rows"], strict=True):
        require(all(data[k] == old[k] == row[k] for k in IDENTITY), "matching window identity")
        segments = [(name, *(Q.from_float(float.fromhex(v)) for v in values)) for name, *values in profile["segments"]]
        segments = [parts for parts in segments if parts[-1]]
        times = tuple(parts[-1] for parts in segments)
        orders = itineraries(tuple(parts[0] for parts in segments), times, plan["proof_grid_s"])
        require(len(orders) == old["order_counts"]["both"], "independent permutation coverage")
        counts["windows"] += 1
        for offset, temp, mode, comparator in product(plan["prior_discharge_s"], plan["temperature_C"], MODES, COMPARATORS):
            card = row["offsets"][str(offset)][f"{temp}/{mode}/{comparator}"]
            design = old["budgets"]["0"][f"both/{temp}/{mode}"][comparator]["3"]
            counts["panels"] += 1
            if not design["eligible"]:
                require(card == {"status": "no_parent_design"}, "parent has no selected witness")
                continue
            rate = design["trace_choice"][-1]
            if comparator == "all_cells":
                selected = {cell: waves[(MODEL, cell, temp, rate), -1] for cell in spec["cells"]}
            else:
                cell = design["trace_choice"][0]
                selected = {cell: waves[(MODEL, cell, temp, rate), 1]}
            duration = sum(times)
            voltage_cells = [cell for cell, (volts, _, _, _) in selected.items() if volts < offset+duration]
            thermal_cells = [cell for cell, (_, rise, _, _) in selected.items()
                             if mode == "surface_5K" and rise < offset+duration]
            if voltage_cells or thermal_cells:
                require(card == {"status": "failed_horizon", "voltage_or_recording_cells": voltage_cells,
                                 "surface_cells": thermal_cells}, "independent horizon gates")
                continue
            root = Q(design["root_mass_witness"], config["root_mass_ticks_per_unit"])
            active = Q(config["active_cell_mass_fraction"])*(root*root-Q(data["dry_kg"]))
            power = [a*root**3+b*root**2+c for _, a, b, c, _ in segments]
            demand = sum(p*dt for p, dt in zip(power, times, strict=True))
            totals = []
            power_ratios = []
            causal_lowers = []
            sampled_uppers = []
            for _, _, scan, energy in selected.values():
                origin = energy(offset)
                totals.append(active*(energy(offset+duration)-origin)/demand)
                for holds, intervals in orders:
                    instant = min(active*scan(offset+a, offset+b)/power[j] for a, b, j in holds)
                    power_ratios.append(instant)
                    elapsed_demand = Q(0)
                    low = Q(1)
                    sampled_uppers.append(active*scan(offset, offset)/power[0])
                    for a, b, j in intervals:
                        if a:
                            low = min(low, active*(energy(offset+a)-origin)/elapsed_demand)
                        else:
                            low = min(low, active*scan(offset+a, offset+b)/power[j])
                        elapsed_demand += (b-a)*power[j]
                        low = min(low, active*(energy(offset+a)-origin+scan(offset+a, offset+b)*(b-a))/elapsed_demand)
                        sampled_uppers.append(active*(energy(offset+b)-origin)/elapsed_demand)
                    causal_lowers.append(max(low, instant))
                    counts["prefix_intervals"] += len(intervals)
                    counts["specimen_order_checks"] += 1
            observed_power, total = min(Q(1), *power_ratios), min(Q(1), *totals)
            lower = min(Q(1), *causal_lowers)
            upper = min(Q(1), *sampled_uppers)
            require(observed_power <= lower <= upper <= total, "independent bound nesting")
            require(card == {"status": "eligible", "power_bp": [floor(unit*observed_power), ceil(unit*observed_power)],
                             "buffer_bp": [floor(unit*lower), ceil(unit*upper)],
                             "total_bp": [floor(unit*total), ceil(unit*total)]}, "independent certificate agreement")
            counts["eligible"] += 1
    require(study["summary"] == summarize(study["rows"], plan["prior_discharge_s"]), "cohort aggregation")
    return {"status": "PASS", "counts": dict(counts), "study": marker["study"]}


if __name__ == "__main__":
    args = arguments()
    inputs, method = bind(args.producer_root)
    marker = admit(method, args.freeze_sha256)
    result = recorded(marker, args.study_sha256)
    report = audit(inputs, marker, result) | {"freeze_sha256": args.freeze_sha256, "study_sha256": args.study_sha256}
    print(encode(report).decode(), end="")
