"""Verify opening stock bounds with literal flows and backward reserves."""

from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import product
from math import floor

from run_buffer_precharge import encode, reference_rows, require, summary, timing
from audit_energy_buffer import itineraries
from audit_resources import flow_enclosure, source_table


def reserve(tape):
    remaining = peak = 0
    for stock in reversed(tape):
        remaining = max(0, remaining-stock)
        peak = max(peak, remaining)
    return remaining, peak


def independent_events(physics, key, installed, series, records, events, counts):
    names, durations, watts, sources, _, cell, _, _, targets, _, kernel = physics
    offset = key[1]
    demand = [power*Q(targets["50"]["load_bp"], 10000) for power in watts]
    c, d, scale = kernel["arms"]["losses_limited_charge"]
    charge_cap = floor(max(watts)*scale/100)
    orders = itineraries(names, durations, kernel["grid_s"])
    load = {time: [0, 0, 0, 0, Q(0)] for time in events}
    for source in sources:
        _, measurement = records[source]

        @cache
        def segment(i, left, right, strings):
            low, high, work = measurement(left+offset, right+offset)
            active = strings*series*cell
            lower, upper = active*low-demand[i], active*high-demand[i]
            duration = right-left
            a, b = flow_enclosure(lower, upper, active*work-demand[i]*duration, duration, Q(c, 20), Q(d, 20), charge_cap)
            counts["literal_flow_integrals"] += 1
            return a, b, max(Q(0), -lower)

        for _, cells in orders:
            for time in sorted(events):
                lower, upper = [], []
                peak = Q(0)
                for a, b, i in cells:
                    if a < time < b:
                        pieces = ((a, time, installed), (time, b, installed-1))
                        counts["split_event_cells"] += 1
                    else:
                        pieces = ((a, b, installed if b <= time else installed-1),)
                    for left, right, strings in pieces:
                        lo, hi, watts_needed = segment(i, left, right, strings)
                        lower.append(lo)
                        upper.append(hi)
                        peak = max(peak, watts_needed)
                worst_open, worst_draw = reserve(lower)
                best_open, best_draw = reserve(upper)
                load[time] = list(map(max, zip(load[time], (best_open, worst_open, best_draw, worst_draw, peak), strict=True)))
                counts["independent_path_reserves"] += 1
        segment.cache_clear()
    return load


def controls():
    checked = 0
    for tape in product(range(-2, 3), repeat=4):
        opening, drawdown = reserve(tape)
        for capacity in range(4):
            for stock in range(capacity+1):
                state = stock
                delivered = True
                for change in tape:
                    state = min(capacity, state+change)
                    if state < 0:
                        delivered = False
                        break
                require(delivered == (opening <= stock and drawdown <= capacity),
                        "independent literal stock control obeys both bounds")
                checked += 1
    return checked


def audit(plan, original, inputs, common, old, fine, saved, marker):
    require(all(saved[k] == v for k, v in marker.items()), "same pinned opening stock result")
    census, counts = Counter(), Counter()
    records = source_table(timing.prior.binding_from(inputs))
    refined = reference_rows(fine)
    for (key, physics, witness, _), base, row in zip(timing.panels(original, inputs, common, census),
                                                   old["rows"], saved["rows"], strict=True):
        require(key == base["case"] == row["case"] and witness["parallel"] == base["parallel"]
                and Q(witness["buffer_kg"]) == Q(base["buffer_kg"]), "matched fixed source and buffer")
        series, strings, mass = original["fixed_series"], witness["parallel"], Q(witness["buffer_kg"])
        device = physics[9][original["rating"]]
        capacity, output = 3600000*device["usable_Wh_per_kg"]*mass, device["output_W_per_kg"]*mass
        h = sum(physics[1])
        require(capacity == Q(row["capacity_mJ"]) and output == Q(row["output_W"]), "preserve installed capacity and output")
        opening_cases = row["timing_s"]
        require(opening_cases.keys() == set(map(str, plan["opening_percent"])), "every opening fraction recorded")
        times = {Q(0)} | {Q(t) for endpoints in opening_cases.values() for t in endpoints if t is not None}
        refinement = refined.get(tuple(key))
        original_bounds = tuple(Q(base[label]["s"]) for label in ("excluded", "feasible"))
        inherited = refinement or original_bounds
        if refinement is not None:
            physics = physics[:-1] + (physics[-1] | {"grid_s": 1},)
            counts["refined_empty_controls"] += 1
            require(original_bounds[0] <= inherited[0] < inherited[1] <= original_bounds[1], "fine empty bracket nested")
        require(tuple(map(Q, opening_cases["0"])) == inherited, "same inherited empty-buffer boundary")
        verified = independent_events(physics, key, strings, series, records, times, counts)
        start = row["start_resources"]
        a, b, c, d, peak = verified[Q(0)]
        require(start["opening_stock_mJ"][0] <= a <= b <= start["opening_stock_mJ"][1]
                and start["drawdown_mJ"][0] <= c <= d <= start["drawdown_mJ"][1]
                and Q(start["discharge_W"]) == peak, "independent time-zero resource enclosure")
        last_pass = h
        for pct in plan["opening_percent"]:
            lo, hi = opening_cases[str(pct)]
            hi = Q(hi)
            initial = capacity*Q(pct, 100)
            require(0 <= hi <= last_pass and (lo is None or 0 <= Q(lo) < hi), "nested certified time bounds under opening stock")
            last_pass = hi
            _, worst_open, _, worst_drop, peak = verified[hi]
            require(peak <= output and worst_open <= initial and worst_drop <= capacity, "independent attaining time")
            if lo is not None:
                best_open, _, best_drop, _, peak = verified[Q(lo)]
                require(peak > output or best_open > initial or best_drop > capacity, "independent excluded time")
                counts["excluded_endpoints_checked"] += 1
            counts["feasible_endpoints_checked"] += 1
            counts["timing_enclosures_checked"] += 1
        counts["cases_checked"] += 1
    require(census == old["cohort"] == saved["cohort"] == original["expected"]
            and counts["refined_empty_controls"] == len(refined), "complete census and timing refinement controls")
    require(encode(summary(plan, saved["rows"], census)) == encode(saved["summary"]), "independently verified scope and counts")
    counts["small_exhaustive_controls"] = controls()
    return {"status": "PASS", "cohort": census, "counts": counts}
