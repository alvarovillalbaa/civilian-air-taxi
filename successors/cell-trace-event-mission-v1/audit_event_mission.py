"""Verify late-event retention by independent stock walks on every interval."""

from bisect import bisect_right
from collections import Counter
from fractions import Fraction as Q
from functools import cache
from itertools import pairwise
import json
from math import floor

from audit_event_reserve import flow_enclosure,itineraries,source_table
from audit_event_window import verify_leaf
from run_event_mission import LABELS,encode,require,selected,summarize,timing


def verify_case(plan,inherited,original,key,physics,witness,archive,row,records,counts):
    names,durations,watts,sources,_,cell,_,_,targets,_,kernel = physics
    live,series = witness["parallel"],original["fixed_series"]
    capacity,output = (Q(archive[k]) for k in ("capacity_mJ","output_W"))
    opening = capacity*Q(inherited["opening_percent"],100)
    demand = [power*Q(targets["50"]["load_bp"],10000) for power in watts]
    c,d,scale = kernel["arms"]["losses_limited_charge"]
    c,d = Q(c,20),Q(d,20)
    cap = floor(max(watts)*scale/100)
    horizon = Q(row["horizon_s"])
    require(horizon == sum(durations) and horizon > 900,"full registered mission horizon")
    orders = itineraries(names,durations,kernel["grid_s"])
    reported = set(row["late_windows"])
    require(reported == set(LABELS),"complete set of late windows")
    edges = [*map(Q,plan["late_window_checkpoints_s"]),horizon]
    windows = list(zip(LABELS,edges[:-1],edges[1:],strict=True))
    tracked = {label:Counter() for label in LABELS}
    for label,a,b in windows:
        result = row["late_windows"][label]
        lo,hi = map(Q,result["minimum_retention"])
        ref_path,time = result["lower_witness"]
        require(list(map(Q,result["event_interval_s"])) == [a,b] and 0 <= lo <= hi <= 1
                and len(result["interior_splits_s_by_path"]) == len(sources)*len(orders)
                and a <= Q(time) <= b and 0 <= ref_path < len(sources)*len(orders)
                and result["width_target_met"] == (hi-lo <= Q(plan["target_retention_width"])),
                "valid late retention partition and attaining witness")

    path_index = 0
    for source in sources:
        _,measurement = records[source]

        @cache
        def segment(at,end,j,strings):
            low,high,work = measurement(at+key[1],end+key[1])
            mass = strings*series*cell
            p,q = mass*low-demand[j],mass*high-demand[j]
            require(-p <= output,"literal output power bound")
            return flow_enclosure(p,q,mass*work-demand[j]*(end-at),end-at,c,d,cap)

        def rate(power):
            return 1000*(power/d if power < 0 else min(cap,power)*c)

        for _,tape in orders:
            endpoints = [a for a,_,_ in tape]+[tape[-1][1]]
            require(endpoints[-1] == horizon,"literal mission completion")
            forward,backward = [(opening,opening)],[(Q(0),Q(0))]
            for a,b,j in tape:
                delta_lo,delta_hi = segment(a,b,j,live)
                low,high = forward[-1]
                forward.append((min(capacity,low+delta_lo),min(capacity,high+delta_hi)))
            for a,b,j in reversed(tape):
                delta_lo,delta_hi = segment(a,b,j,live-1)
                low,high = backward[-1]
                backward.append((max(0,low-delta_hi), max(0,high-delta_lo)))
            backward.reverse()
            require(max(x[1] for x in backward) <= capacity and backward[0][1] <= opening
                    and min(x[0] for x in forward) >= 0,"literal intact-retention dominance")

            @cache
            def at(time):
                if time == horizon:
                    return (*forward[-1],Q(0),Q(0))
                i = bisect_right(endpoints,time)-1
                a,b,j = tape[i]
                if time == a:
                    return (*forward[i],*backward[i])
                lo,hi = segment(a,time,j,live)
                after_lo,after_hi = segment(time,b,j,live-1)
                al,ah = forward[i]
                bl,bh = backward[i+1]
                return min(capacity,al+lo),min(capacity,ah+hi),max(0,bl-after_hi),max(0,bh-after_lo)

            require(at(horizon)[2:] == (0,0),"no requirement after final integration point")
            counts["completion_endpoints"] += 1
            for label,start,stop in windows:
                result = row["late_windows"][label]
                lo,hi = map(Q,result["minimum_retention"])
                ref_path,time = result["lower_witness"]
                time = Q(time)
                new = list(map(Q,result["interior_splits_s_by_path"][path_index]))
                base = [start]+[x for x in endpoints if start < x < stop]+[stop]
                require(new == sorted(set(new)) and not set(base).intersection(new) and all(start < x < stop for x in new),
                        "strictly separated late interior cuts")
                cover = sorted(base+new)
                for a,b in pairwise(cover):
                    j = tape[bisect_right(endpoints,a)-1][2]
                    minimum,maximum,_ = measurement(a+key[1],b+key[1])
                    rates = tuple(rate(power*strings*series*cell-demand[j]) for strings in (live,live-1)
                                  for power in (minimum,maximum))
                    if hi < 1:
                        require(verify_leaf(at(a),at(b),capacity,b-a,rates,hi),"literal continuous late-window upper bound")
                    tracked[label]["leaves"] += 1
                tracked[label]["base_cells"] += len(base)-1
                tracked[label]["point_observations"] += len(cover)
                if path_index == ref_path:
                    _,high,low,_ = at(time)
                    require(time in cover and (low == 0 or high > 0) and lo <= (low/high if low else Q(0)),
                            "literal late-window lower witness")
                    counts["lower_witnesses"] += 1
            at.cache_clear()
            path_index += 1
        segment.cache_clear()
    counts["matched_paths"] += path_index
    for label,local in tracked.items():
        require(dict(local) == row["late_windows"][label]["counts"],"complete independently checked interval cover")
        counts.update(local)


def audit(plan,inputs,checkpoints,early,result,marker):
    inherited,original,sources,common,old,fine,prior = inputs
    require(all(result[key] == v for key,v in marker.items()),"same complete mission study")
    records = source_table(timing.prior.binding_from(sources))
    counts = Counter()
    roster = selected(original,sources,common,old,fine,prior)
    for (key,physics,witness,archive),check,past,row in zip(roster,checkpoints["rows"],early["rows"],result["rows"],strict=True):
        require(key == check["case"] == past["case"] == row["case"],"same verified early and late case")
        verify_case(plan,inherited,original,key,physics,witness,archive,row,records,counts)
        require(row["prefix_retention"]["300"] == past["minimum_retention"],"early bound retained exactly")
        previous = list(map(Q,past["minimum_retention"]))
        late = []
        for label in LABELS:
            bound = list(map(Q,row["late_windows"][label]["minimum_retention"]))
            late.append(bound)
            previous = [max(a,b) for a,b in zip(previous,bound,strict=True)]
            require(previous == list(map(Q,row["prefix_retention"][label])),"literal cumulative maximum")
        require(list(map(Q,row["late_maximum"])) == list(map(max,zip(*late,strict=True))),"literal late maximum")
        counts["cases"] += 1
    require(counts["cases"] == plan["expected_cases"] == result["selected_cases"]
            and counts["matched_paths"] == plan["expected_paths"] == result["paths"] == counts["completion_endpoints"]
            and counts["lower_witnesses"] == 3*counts["cases"],"complete cohort and all late witnesses")
    expected = json.loads(encode(summarize(plan,result["rows"])))
    require(expected == result["summary"],"literal cumulative coverage summary")
    return {"status":"PASS","counts":dict(counts)}
