"""Verify continuous retention via independent stock walks and strict inequalities."""

from bisect import bisect_right
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import pairwise
from math import floor

from audit_event_reserve import flow_enclosure, itineraries, source_table
from run_event_window import require, selected, summarize, timing


def has_strict_solution(lines, duration):
    """Intersect strict affine halfspaces with a closed time interval."""
    lo, hi = Q(0), duration
    for m, c in lines:
        if m > 0:
            lo = max(lo, -c/m)
        elif m < 0:
            hi = min(hi, -c/m)
        elif c <= 0:
            return False
    return lo < hi or (lo == hi and all(m*lo+c > 0 for m, c in lines))


def verify_leaf(left, right, cap, length, rates, retention):
    as_lo, _, _, bs_hi = left
    ae_lo, _, _, be_hi = right
    intact_min, intact_max, reduced_min, reduced_max = rates
    lower_lines = [(intact_min, as_lo), (intact_max, ae_lo-intact_max*length), (0, 0)]
    upper_lines = [(reduced_max, bs_hi), (reduced_min, be_hi-reduced_min*length)]
    overflow = [(m, c-retention*cap) for m, c in upper_lines]
    demand = [(m-retention*n, c-retention*d) for m, c in upper_lines for n, d in lower_lines]
    return not has_strict_solution(overflow, length) and not has_strict_solution(demand, length)


def verify_case(plan, inherited, row, original, key, physics, witness, archived, records, counts):
    names, durations, watts, sources, _, cell, _, _, targets, _, kernel = physics
    live = witness["parallel"]
    series = original["fixed_series"]
    capacity, output = (Q(archived[k]) for k in ("capacity_mJ", "output_W"))
    opening = capacity*Q(inherited["opening_percent"], 100)
    demand = [power*Q(targets["50"]["load_bp"], 10000) for power in watts]
    charge_ratio, discharge_ratio, scale = kernel["arms"]["losses_limited_charge"]
    c, d = Q(charge_ratio, 20), Q(discharge_ratio, 20)
    cap = floor(max(watts)*scale/100)
    orders = itineraries(names, durations, kernel["grid_s"])
    retained_lo, retained_hi = map(Q, row["minimum_retention"])
    ref_path, ref_time = row["lower_witness"]
    ref_time = Q(ref_time)
    start, stop = map(Q, plan["event_window_s"])
    all_splits = row["splits_s_by_path"]
    require(len(all_splits) == len(sources)*len(orders) and start == 0 <= ref_time <= stop < sum(durations)
            and 0 <= ref_path < len(all_splits) and 0 <= retained_lo <= retained_hi <= 1, "same path roster and bounds")
    require(row["width_target_met"] == (retained_hi-retained_lo <= Q(plan["target_retention_width"])),
            "retained width uncertainty")
    verified = Counter()
    path_index = 0
    for source in sources:
        _, measurement = records[source]

        @cache
        def segment(at, end, j, strings):
            low, high, work = measurement(at+key[1], end+key[1])
            mass = strings*series*cell
            p, q = mass*low-demand[j], mass*high-demand[j]
            require(-p <= output, "literal output power bound")
            return flow_enclosure(p, q, mass*work-demand[j]*(end-at), end-at, c, d, cap)

        def rate(power):
            return 1000*(power/d if power < 0 else min(cap, power)*c)

        for _, tape in orders:
            endpoints = [a for a, _, _ in tape]+[tape[-1][1]]
            forward, backward = [(opening, opening)], [(Q(0), Q(0))]
            for a, b, j in tape:
                delta_lo, delta_hi = segment(a, b, j, live)
                low, high = forward[-1]
                forward.append((min(capacity, low+delta_lo), min(capacity, high+delta_hi)))
            for a, b, j in reversed(tape):
                delta_lo, delta_hi = segment(a, b, j, live-1)
                low, high = backward[-1]
                backward.append((max(0, low-delta_hi), max(0, high-delta_lo)))
            backward.reverse()
            require(max(b[1] for b in backward) <= capacity and backward[0][1] <= opening
                    and min(f[0] for f in forward) >= 0, "independent intact-retention dominance control")

            @cache
            def at(time):
                i = bisect_right(endpoints, time)-1
                a, b, j = tape[i]
                if time == a:
                    return (*forward[i], *backward[i])
                lo, hi = segment(a, time, j, live)
                after_lo, after_hi = segment(time, b, j, live-1)
                al, ah = forward[i]
                bl, bh = backward[i+1]
                return min(capacity, al+lo), min(capacity, ah+hi), max(0, bl-after_hi), max(0, bh-after_lo)

            new = list(map(Q, all_splits[path_index]))
            base = [x for x in endpoints if x < stop]+[stop]
            require(new == sorted(set(new)) and not set(base).intersection(new) and all(0 < x < stop for x in new),
                    "strictly separated interior subdivisions")
            cover = sorted(base+new)
            for a, b in pairwise(cover):
                j = tape[bisect_right(endpoints, a)-1][2]
                minimum, maximum, _ = measurement(a+key[1], b+key[1])
                rates = tuple(rate(power*strings*series*cell-demand[j])
                              for strings in (live, live-1) for power in (minimum, maximum))
                if retained_hi < 1:
                    require(verify_leaf(at(a), at(b), capacity, b-a, rates, retained_hi), "literal continuous retention upper bound")
                verified["leaves"] += 1
            verified["base_cells"] += len(base)-1
            verified["point_observations"] += len(set(cover).union(map(Q, inherited["event_seconds"])))
            if path_index == ref_path:
                _, high, low, _ = at(ref_time)
                require(ref_time in set(cover).union(map(Q, inherited["event_seconds"]))
                        and retained_lo <= (low/high if low else Q(0)), "literal point witness for the lower bound")
                counts["lower_witnesses"] += 1
            at.cache_clear()
            path_index += 1
        segment.cache_clear()
    require(dict(verified) == row["counts"], "complete continuous cover and probe counts")
    counts.update(verified)
    counts["matched_paths"] += path_index


def audit(plan, inputs, archive, result, marker):
    inherited, original, sources, common, old, fine, prior = inputs
    require(all(result[k] == v for k, v in marker.items()) and result["event_window_s"] == plan["event_window_s"],
            "same continuous event window")
    records = source_table(timing.prior.binding_from(sources))
    counts = Counter()
    for (key, physics, witness, archived), old_row, row in zip(
        selected(original, sources, common, old, fine, prior), archive["rows"], result["rows"], strict=True
    ):
        require(key == old_row["case"] == row["case"] and row["checkpoint_minimum_retention"]
                == old_row["event"]["all_checkpoints"]["minimum_retention"], "same fixed designs and checkpoints")
        verify_case(plan, inherited, row, original, key, physics, witness, archived, records, counts)
        counts["cases"] += 1
    require(counts["cases"] == counts["lower_witnesses"] == result["selected_cases"] == 193, "complete selected cases")
    expected = summarize(inherited, result["rows"])
    expected["worst_minimum_retention"] = list(map(str, expected["worst_minimum_retention"]))
    require(expected == result["summary"], "audited continuum coverage summary")
    return {"status": "PASS", "counts": dict(counts)}
