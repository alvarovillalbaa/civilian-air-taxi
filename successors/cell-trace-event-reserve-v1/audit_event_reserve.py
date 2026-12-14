"""Rebuild the event stock with independent flow, clipping and reserve walks."""

from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import product
from math import floor

from run_event_reserve import require, selected, summarize, timing
from audit_energy_buffer import itineraries
from audit_resources import flow_enclosure, source_table


def forward(tape, capacity, initial):
    state = initial
    for delta in tape:
        state = min(capacity, state+delta)
        require(state >= 0, "literal prefix stays feasible")
    return state


def backward(tape, capacity):
    state = 0
    for delta in reversed(tape):
        state = max(0, state-delta)
        require(state <= capacity, "literal suffix stays within installed capacity")
    return state


def controls():
    count = 0
    for prefix, suffix in product(((3, -2, 1), (-1, 4, -2), (-2, -1, 0), (0, 0, 0)), repeat=2):
        arriving = forward(prefix, 5, Q(3))
        requirement = backward(suffix, 5)
        for kept in map(Q, (0, "1/4", "1/2", "3/4", 1)):
            state = arriving*kept
            margins = [state]
            for delta in suffix:
                state = min(5, state+delta)
                margins.append(state)
            require((min(margins) >= 0) == (arriving*kept >= requirement), "literal event haircut control")
            count += 1
    return count


def rebuild(original, key, physics, witness, records, times, opening, capacity, output, counts):
    names, durations, watts, sources, _, cell, _, _, targets, _, kernel = physics
    live = witness["parallel"]
    series = original["fixed_series"]
    demand = [power*Q(targets["50"]["load_bp"], 10000) for power in watts]
    charge, discharge, scale = kernel["arms"]["losses_limited_charge"]
    cap = floor(max(watts)*scale/100)
    events = {at: [] for at in times}
    orders = itineraries(names, durations, kernel["grid_s"])

    for source in sources:
        _, measurement = records[source]

        @cache
        def segment(at, end, j, strings):
            mass = strings*series*cell
            minimum, maximum, work = measurement(at+key[1], end+key[1])
            lo, hi = mass*minimum-demand[j], mass*maximum-demand[j]
            duration = end-at
            require(-lo <= output, "independent flow fits output power")
            counts["integrated_cells"] += 1
            return flow_enclosure(lo, hi, mass*work-demand[j]*duration, duration, Q(charge, 20), Q(discharge, 20), cap)

        for _, tape in orders:
            for at in times:
                before, after = [], []
                for left, right, j in tape:
                    if left < at:
                        before.append(segment(left, min(right, at), j, live))
                    if at < right:
                        after.append(segment(max(at, left), right, j, live-1))
                available = tuple(forward([cell[k] for cell in before], capacity, opening) for k in (0, 1))
                required = tuple(backward([cell[k] for cell in after], capacity) for k in (1, 0))
                kept = (required[0]/available[1] if required[0] else Q(0),
                        required[1]/available[0] if required[1] else Q(0))
                events[at].append((kept, available, required))
                counts["literal_event_paths"] += 1
        segment.cache_clear()
    return events


def check_interval(interval, measured):
    lo, hi = map(Q, interval)
    require(lo <= measured[0] <= measured[1] <= hi, "independent stock or retention enclosure")
    return [lo, hi]


def audit(plan, original, inputs, common, old, fine, prior, saved, marker):
    require(all(saved[k] == v for k, v in marker.items()) and saved["parent_cohort"] == prior["cohort"], "study lineage")
    counts = Counter(literal_controls=controls())
    records = source_table(timing.prior.binding_from(inputs))
    for (key, physics, witness, archived), row in zip(selected(original, inputs, common, old, fine, prior),
                                                    saved["rows"], strict=True):
        require(key == row["case"], "matched case")
        cap, output = (Q(archived[k]) for k in ("capacity_mJ", "output_W"))
        opening = cap*Q(plan["opening_percent"], 100)
        require(opening == Q(row["opening_stock_mJ"]), "same initial energy")
        observed = rebuild(original, key, physics, witness, records, plan["event_seconds"], opening, cap, output, counts)
        retained = []
        for at, paths in observed.items():
            cell = row["event"][str(at)]
            require(len(paths) == cell["paths"], "all registered trace orders checked")
            kept, available, required = zip(*paths, strict=True)
            retained.append(check_interval(cell["minimum_retention"], tuple(map(max, zip(*kept, strict=True)))))
            check_interval(cell["least_arriving_stock_mJ"], tuple(map(min, zip(*available, strict=True))))
            check_interval(cell["largest_suffix_requirement_mJ"], tuple(map(max, zip(*required, strict=True))))
            counts["case_checkpoints"] += 1
        require(row["event"]["all_checkpoints"]["minimum_retention"] == list(map(str, map(max, zip(*retained, strict=True)))),
                "worst case retention across registered checkpoints")
        counts["cases"] += 1
    require(counts["cases"] == saved["selected_cases"] == 193, "all selected cases audited")
    for row in saved["rows"]:
        for cell in row["event"].values():
            cell["minimum_retention"] = list(map(Q, cell["minimum_retention"]))
    expected = summarize(plan, saved["rows"])
    for cell in expected.values():
        cell["worst_minimum_retention"] = list(map(str, cell["worst_minimum_retention"]))
    require(expected == saved["summary"], "all reported classifications match audited enclosures")
    return {"counts": counts, "status": "PASS"}
