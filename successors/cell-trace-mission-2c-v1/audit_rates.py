"""Independently check horizon, mass witnesses and cubic exclusions."""

import argparse
from collections import Counter, defaultdict
import csv
from decimal import Decimal
from fractions import Fraction as Q
from functools import cache
import gzip
from itertools import product
from math import isqrt
from pathlib import Path
import sys

from run_rates import BASE, HERE, bind, digest, encode, read, require, verify

sys.path.insert(0, str(BASE))
from audit import build_phase_minima, check_alternatives, record
sys.path.pop(0)


def first_at_surface(trace, allowance, bias):
    time, _, _, base = trace[0]
    before = time
    slack = allowance
    for t, _, _, value in trace[1:]:
        following = allowance + base - value - bias
        if following <= 0:
            return before - time + slack*(t-before)/(slack-following)
        before, slack = t, following
    return before-time


def audit(plan,binding,result,pin):
    config, windows, inherited, spec, inputs, (cutoff, e, thermal, allowance) = binding
    traces = {}
    for file, rates, total in inputs:
        parts = defaultdict(list)
        with gzip.open(file,"rt",encoding="ascii") as stream:
            for row in csv.DictReader(stream):
                chem,cell,rate,temp = row["workbook"].split("_")
                key = chem,int(cell[1:]),int(temp[:2]),int(rate[:-1])
                t,v,i,ts = (Q(Decimal(row[k])) for k in ("step_s","voltage_v","current_a","surface_c"))
                parts[key].append((t,v,-i,ts))
        require(set(parts)==set(product(spec["models"],spec["cells"],spec["ambient_c"],rates))
                and sum(map(len,parts.values()))==total,"independent producer cohort parse")
        traces.update(parts)
    electrical, bounded = {},{}
    for key, trace in traces.items():
        mass = Q(str(spec["models"][key[0]]["listed_mass_kg"]))
        waveform = [point[:3] for point in trace]
        electrical[key] = tuple(record(waveform,mass,cutoff,sign*e) for sign in (-1,1))
        bounded[key] = tuple((min(stop,first_at_surface(trace,allowance,-sign*thermal)),scan)
                             for (stop,scan),sign in zip(electrical[key],(-1,1),strict=True))

    # Both clocks are built independently by enumerating all hold placements.
    @cache
    def screens(durations,clock):
        return tuple(build_phase_minima(config,w,durations,clock) for w in (electrical,bounded))

    def choices(entry,model,temp,labels):
        all_six, best = {},{}
        for rate in labels:
            minima = []
            for cell in spec["cells"]:
                low,high = entry[model,cell,temp,rate]
                minima.append(low)
                if high is not None:
                    best[cell,rate] = high
            if None not in minima:
                all_six[rate,] = tuple(map(min,zip(*minima,strict=True)))
        return {"all_cells":all_six,"best_cell":best}

    require(result["study"] == plan["study"] and result["freeze_sha256"] == pin
            and result["rate_labels_C"] == [1,2,3] and result["surface_rise_allowance_K"] == str(allowance),
            "same mission study and limits")
    scale, unit = config["root_mass_ticks_per_unit"],config["fraction_ticks_per_unit"]
    checked = Counter()
    for (base,mass,profile),row,old in zip(windows,result["rows"],inherited["rows"],strict=True):
        require(all(row[k]==base[k]==old[k] for k in ("parent_index","mission_id","geometry_id","architecture")),
                "same mass-limited scenario")
        dry = Q(base["dry_kg"])
        inner = tuple(map(Q,mass["inner_kg"]))
        roots = [(Q(x)+dry)*scale**2 for x in mass["outer_kg"]]
        outer = isqrt(int(roots[0])),isqrt(int(roots[1]))+1
        curves,durations = zip(*((tuple(Q(float.fromhex(x)) for x in values),Q(float.fromhex(dt)))
                                 for _,*values,dt in profile["segments"] if float.fromhex(dt)>0))
        keys = {f"{clock}/{temp}/{model}" for clock,temp,model in
                product(config["clock_arms"],spec["ambient_c"],spec["models"])}
        require(set(row["electrical"])==set(row["surface_5K"])==keys,"complete horizon and sensing arms")
        for clock,temp,model in product(config["clock_arms"],spec["ambient_c"],spec["models"]):
            key = f"{clock}/{temp}/{model}"
            electric, coupled = screens(durations,clock)
            for mode,entry,labels,actual in (
                ("prior",electric,(1,3),old["arms"][key]),
                ("electrical",electric,(1,2,3),row["electrical"][key]),
                ("surface_5K",coupled,(1,2,3),row["surface_5K"][key]),
            ):
                for name,tape in choices(entry,model,temp,labels).items():
                    checked[f"{mode}_upper_exclusions"] += check_alternatives(
                        actual[name],tape,unit,scale,dry,inner,outer,curves)
                    checked[f"{mode}_rows"] += 1
                    checked[f"{mode}_positive_witnesses"] += actual[name]["bounds_bp"][0]>0
    for mode in ("electrical","surface_5K"):
        metrics = result["summary"][mode]
        keys = result["rows"][0][mode]
        require(set(keys)==set(metrics),"same aggregate denominator")
        for tag in keys:
            for name in ("all_cells","best_cell"):
                comparable = [(row["parent_index"],row[mode][tag][name]) for row in result["rows"]]
                bounds = [card["bounds_bp"] for _,card in comparable]
                choice = max(comparable,key=lambda x:x[1]["bounds_bp"])
                stats = {"maximum_bracket_bp":[max(a for a,_ in bounds),max(b for _,b in bounds)],
                         "best_witness_parent_index":choice[0],
                         "full_demand_passes":sum(a==unit for a,_ in bounds),
                         "full_demand_excluded":sum(b<unit for _,b in bounds),
                         "no_recorded_horizon":sum(card["eligible"]==0 for _,card in comparable),
                         "positive_lower":sum(a>0 for a,_ in bounds),
                         "winning_rate_counts_on_positive_fraction":dict(Counter(
                             str(card["trace_choice"][-1]) for _,card in comparable if card["bounds_bp"][0]>0))}
                require(metrics[tag][name]==stats,"independent completeness and summary")
    require(screens.cache_info().currsize==result["distinct_phase_ledger_order_arms"]
            and checked["prior_rows"]==result["prior_electrical_checks"],"complete controls")
    return {"status":"PASS","distinct_measured_traces":len(traces),"checked_windows":len(windows),**checked}


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--producer-root",type=Path,required=True)
    parser.add_argument("--freeze-sha256",required=True)
    args=parser.parse_args()
    plan=read(HERE/"protocol.json")
    verify(plan,args.freeze_sha256)
    path=HERE/"results/study.json"
    report=audit(plan,bind(plan,args.producer_root),read(path),args.freeze_sha256)
    print(encode(report | {"study_sha256":digest(path)}).decode(),end="")
