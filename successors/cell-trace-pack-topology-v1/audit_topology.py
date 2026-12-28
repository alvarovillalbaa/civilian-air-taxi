"""Independently validate topology bounds, integer search and witness stock."""

from bisect import bisect_left
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import product
from math import ceil, floor

from run_topology import MODEL, admit, allocation, arguments, bind, encode, ideal, panels, recorded, require
from audit_energy_buffer import itineraries
from audit_resources import bounds, displacement, flow_enclosure, source_table


def prefix_table(binding):
    _, _, _, spec, files, (_, error, _, _) = binding
    sources = {}
    for key, raw in ideal.parent.selected_traces(spec | {"label_rates_c": [1, 2, 3]}, files).items():
        times = tuple(r[0]-raw[0][0] for r in raw)
        volts = tuple(r[1] for r in raw)
        for sign in (-1, 1):
            sources[key, sign] = (times, volts, error*sign)
    return sources


@cache
def envelope_at(times, volts, offset, t):
    j = bisect_left(times, t)
    final = volts[j]
    if times[j] != t:
        a, b = times[j-1:j+1]
        final = ((b-t)*volts[j-1]+(t-a)*volts[j])/(b-a)
    values = volts[:j]+(final,)
    return min(values)+offset, max(values)+offset


def capacity_count_span(pack, per_cell, density, loads, available, upper, target):
    cap = density*pack
    inequalities = [(Q(1), pack/per_cell)]
    if upper < 10000:
        inequalities.append((-per_cell*upper, -pack*target))
    for d, a in zip(loads, available, strict=True):
        inequalities.extend(((-a, cap/20-d), (density*per_cell-a, cap-d)))
    min_cell, max_cell = 1, floor(pack/per_cell)
    for gradient, bound in inequalities:
        if gradient == 0:
            if bound < 0:
                return None
        elif gradient > 0:
            max_cell = min(max_cell, floor(bound/gradient))
        else:
            min_cell = max(min_cell, ceil(bound/gradient))
    return [min_cell, max_cell] if min_cell <= max_cell else None


def choices(series, span, pack, per_cell):
    distinct = set()
    if span is None:
        return distinct
    for s in range(series[0], series[1]+1):
        floor_under_cap = floor(19*pack/(20*s*per_cell))
        left = max(s, span[0], s*floor_under_cap)
        first = ((left+s-1)//s)*s
        distinct.update(range(first, span[1]+1, s))
    return distinct


def replay_account(card, counts, observations, capacity):
    positions = set()
    for left, right, label in card["rejections"]:
        require(0 <= left <= right < len(counts), "rejected integer indices contained")
        values = observations[counts[right]]
        reason = "prefix" if values[0] > 0 else "capacity" if values[2] > capacity(counts[left]) else None
        require(label == reason and positions.isdisjoint(range(left, right+1)), "interval stock proof")
        positions.update(range(left,right+1))
    for index in card["unresolved_indices"]:
        require(0 <= index < len(counts) and index not in positions, "distinct unresolved index")
        node = observations[counts[index]]
        require(node[0] == 0 and node[2] <= capacity(counts[index])
                and (node[1] > 0 or node[3] > capacity(counts[index])), "an actually ambiguous observation")
        positions.add(index)
    if card["status"] != "feasible":
        require(len(positions) == len(counts) and card["winner_cells"] is None and card["witness"] is None,
                "whole integer topology set covered")
        require(card["status"] == ("indeterminate" if card["unresolved_indices"] else "stock_excluded"),
                "status follows coverage")
        return
    winner = card["winner_cells"]
    require(winner in counts and counts.index(winner) not in positions, "witness among unexcluded counts")
    values = observations[winner]
    require(values[1] == 0 and values[3] <= capacity(winner), "witness stock and capacity")


def check_witness(physics, identity, bp, n, reported, records):
    names, durations, watts, sources, _, cell, _, _, _, _, kernel = physics
    orders = itineraries(names, durations, kernel["grid_s"])
    offset = identity[1]
    load = [p*Q(bp, 10000) for p in watts]
    cap = floor(max(watts)/10)
    active = n*cell
    checked = [0, 0, 0, 0]
    cells = 0
    for key, (_, intervals) in product(sources, orders):
        _, source = records[key]
        flow = []
        for a, b, j in intervals:
            p, q, energy = source(offset+a, offset+b)
            span = b-a
            flow.append(flow_enclosure(p*active-load[j], q*active-load[j], energy*active-span*load[j],
                                       span, Q(19,20), Q(19,20), cap))
        lo, hi = zip(*flow, strict=True)
        f0, d0 = displacement(hi)
        f1, d1 = displacement(lo)
        checked = list(map(max, zip(checked, (f0, f1, d0, d1), strict=True)))
        cells += len(flow)
    a, b, c, d = reported
    require(a*1000 <= checked[0] <= checked[1] <= b*1000
            and c*1000 <= checked[2] <= checked[3] <= d*1000, "independent measured-flow check")
    return cells


def audit(inputs, marker, doc, census=True):
    plan, (_, (_, (_, (_, binding, _), _), _), _), _ = inputs
    records, voltage = source_table(binding), prefix_table(binding)
    out, witnesses = Counter(), {}
    summary = {}
    require(all(doc[k] == v for k, v in marker.items()), "matched study identity")
    for (identity, original, physics), (key, panel) in zip(panels(inputs), doc["rows"], strict=True):
        require(list(identity) == key, "complete panel roster")
        out["panels"] += 1
        if physics is None:
            require(panel == original, "unchanged ineligible panel")
            continue
        out["eligible"] += 1
        names, durations, watts, sources, pack, cell, per_cell, upper, targets, ratings, kernel = physics
        offset = identity[1]
        end = offset+sum(durations)
        q = [envelope_at(*voltage[ref], end) for ref in sources]
        vmin, vmax = min(a for a, _ in q), max(b for _, b in q)
        require(panel["status"] == "eligible" and list(map(Q, panel["cell_voltage_V"])) == [vmin, vmax],
                "exact measured cell voltage range")
        series = {}
        for name, (low, high) in plan["input_windows_V"].items():
            right = floor(high/vmax)
            admitted = [s for s in range(1,right+1) if s*vmin >= low]
            series[name] = [admitted[0], admitted[-1]] if admitted else None
            out["voltage_certificates"] += 1
        require(panel["series_span"] == series, "exact series admission")
        orders = itineraries(names, durations, kernel["grid_s"])
        minimum = [None]*len(names)
        for ref, (holds, _) in product(sources, orders):
            scan, _ = records[ref]
            for a, b, j in holds:
                value = cell*scan(offset+a,offset+b)
                minimum[j] = value if minimum[j] is None else min(value, minimum[j])
        require(panel["targets"].keys() == targets.keys(), "registered targets")
        for goal, target in targets.items():
            bp = target["load_bp"]
            load = [p*Q(bp,10000) for p in watts]
            actual = panel["targets"][goal]
            observations = dict(actual["stock_probes"])
            require(len(observations) == len(actual["stock_probes"]) and actual["load_bp"] == bp
                    and actual["ratings"].keys() == ratings.keys(), "same target and ratings")
            require(all(bounds(x[:2]) and bounds(x[2:]) for x in observations.values()), "ordered stock bounds")
            for name, rating in ratings.items():
                def capacity(n):
                    return 3600*rating["usable_Wh_per_kg"]*min(pack/20, pack-per_cell*n)
                windows = actual["ratings"][name]
                require(windows.keys() == series.keys(), "all rated input bands")
                span = capacity_count_span(pack, per_cell, rating["output_W_per_kg"], load, minimum, upper, bp)
                for band, allowed in series.items():
                    card = windows[band]
                    tally = summary.setdefault(goal,{}).setdefault(name,{}).setdefault(band,Counter())
                    tally[card["status"]] += 1
                    out["rating_band_certificates"] += 1
                    if name not in target["ratings"]:
                        require(card == {"status":"continuous_exclusion"}, "inherited relaxed exclusion")
                    elif allowed is None:
                        require(card == {"status":"voltage_exclusion"}, "no common integer series count")
                    else:
                        counts = sorted(choices(allowed, span, pack, per_cell))
                        require(card["cell_span"] == span, "exact necessary cell count span")
                        if not counts:
                            require(card["status"] == "integer_or_power_exclusion", "no integer count with output support")
                            continue
                        require(card["distinct_counts"] == len(counts), "integer candidate size")
                        replay_account(card,counts,observations,capacity)
                        if card["status"] == "feasible":
                            w = card["witness"]
                            n, s, p = card["winner_cells"], w["series"], w["parallel"]
                            require(s*p == n and allowed[0] <= s <= allowed[1] and p > 0
                                    and list(map(Q,w["battery_terminal_V"])) == [s*vmin,s*vmax],
                                    "integer voltage witness")
                            require(Q(w["buffer_kg"]) == min(pack/20,pack-n*per_cell), "witness mass balance")
                            if band not in witnesses or bp > witnesses[band][2]:
                                witnesses[band] = (physics,identity,bp,n,observations[n])
    for witness in witnesses.values():
        out["independent_flow_cells"] += check_witness(*witness,records)
        out["independent_witnesses"] += 1
    if census:
        require(out["panels"] == 4048 and out["eligible"] == 2544, "complete topology cohort")
    require(summary == doc["summary"], "same topology aggregation")
    return {"status":"PASS","study":marker["study"],"counts":dict(out)}


if __name__ == "__main__":
    args = arguments()
    inputs, method = bind(args.producer_root)
    marker = admit(method,args.freeze_sha256)
    doc = recorded(marker,args.study_sha256)
    outcome = audit(inputs,marker,doc) | {"freeze_sha256":args.freeze_sha256,"study_sha256":args.study_sha256}
    print(encode(outcome).decode(),end="")
