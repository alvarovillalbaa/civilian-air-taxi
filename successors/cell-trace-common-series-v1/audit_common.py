"""Audit every common-series search and independently check measured-flow witnesses."""

from collections import Counter
from fractions import Fraction as Q
from itertools import product
from math import floor

from run_common import admit, arguments, bind, binding_from, contexts, encode, recorded, require, summary
from audit_energy_buffer import itineraries
from audit_resources import bounds, source_table
from audit_topology import check_witness, replay_account


def installed_options(s, off, pack, per_cell, output_W, loads, minima, ideal_upper, bp):
    h = s*per_cell
    last = floor(pack/h)
    first = max(off+1, floor(19*pack/(20*h)))
    accepted = []
    for p in range(first,last+1):
        live_cells = s*(p-off)
        if ideal_upper < 10000 and live_cells*per_cell*ideal_upper < pack*bp:
            continue
        buffer = min(pack/20,pack-p*h)
        if all(live_cells*w+buffer*output_W >= required for w,required in zip(minima,loads,strict=True)):
            accepted.append(p)
    return accepted


def check_case(card, choices, series, offline, capacity, observations):
    if not choices:
        require(card == {"status":"integer_or_power_exclusion"}, "no admitted installed count")
        return None
    require(card["parallel_span"] == [choices[0],choices[-1]]
            and len(choices) == choices[-1]-choices[0]+1, "complete enumerated parallel span")
    live = [series*(p-offline) for p in choices]
    replay_account(card,live,observations,capacity)
    if card["status"] == "feasible":
        winner = card["winner_cells"]
        installed = card["witness"]["parallel"]
        require(installed in choices and winner == series*(installed-offline), "same installed and live cell count")
        return winner
    return None


def audit(inputs, marker, doc, census=True):
    plan = inputs[0]
    records = source_table(binding_from(inputs))
    out, witnesses = Counter(), {}
    require(all(doc[k] == v for k, v in marker.items()), "same study identity")
    for (key, old, physics), (claim, panel) in zip(contexts(inputs),doc["rows"],strict=True):
        require(key == claim, "same 4048-panel roster")
        out["panels"] += 1
        if physics is None:
            require(old == panel, "retained inherited duration exclusions")
            continue
        out["eligible"] += 1
        names, durations, watts, sources, pack, cell, per_cell, upper, targets, ratings, kernel = physics
        load_bp = targets[plan["target"]]["load_bp"]
        require(panel["status"] == "eligible" and panel["load_bp"] == load_bp, "same intermediate target")
        loads = [w*Q(load_bp,10000) for w in watts]
        orders = itineraries(names,durations,kernel["grid_s"])
        minima = [None]*len(names)
        offset = key[1]
        for ref,(holds,_) in product(sources,orders):
            scan,_ = records[ref]
            for a,b,j in holds:
                p = scan(offset+a,offset+b)*cell
                minima[j] = p if minima[j] is None else min(minima[j],p)
        bands = {}
        for band, values in plan["candidates"].items():
            left,right = old["series_span"][band]
            for s in values:
                if left <= s <= right:
                    bands.setdefault(str(s),[]).append(band)
        require(panel["options"].keys() == bands.keys(), "complete common-series list per panel")
        observations = dict(panel["stock_probes"])
        require(len(observations) == len(panel["stock_probes"])
                and all(bounds(v[:2]) and bounds(v[2:]) for v in observations.values()), "ordered resource envelopes")
        for series, item in panel["options"].items():
            require(item["bands"] == bands[series] and item["ratings"].keys() == ratings.keys(), "voltage and rating support")
            s = int(series)
            for label, ratings_row in item["ratings"].items():
                require(len(ratings_row) == 2, "nominal and offline arms")
                if label not in targets["50"]["ratings"]:
                    require(ratings_row == [{"status":"continuous_exclusion"}]*2, "inherited relaxed exclusion")
                    out["continuous_exclusions"] += 2
                    continue
                device = ratings[label]
                for d, card in enumerate(ratings_row):
                    choices = installed_options(s,d,pack,per_cell,device["output_W_per_kg"],loads,minima,upper,load_bp)
                    out["integer_certificates"] += 1
                    if card.get("from_offline_witness"):
                        harder = ratings_row[1]
                        require(d == 0 and card["status"] == harder["status"] == "feasible"
                                and card["witness"] == harder["witness"] and card["witness"]["parallel"] in choices,
                                "same installed witness passes under lower source availability")
                        out["nominal_from_offline"] += 1
                        continue
                    def capacity(n):
                        return 3600*device["usable_Wh_per_kg"]*min(pack/20,pack-(n+d*s)*per_cell)
                    winner = check_case(card,choices,s,d,capacity,observations)
                    if winner is not None:
                        mass = min(pack/20,pack-card["witness"]["parallel"]*s*per_cell)
                        require(Q(card["witness"]["buffer_kg"]) == mass, "retained outage mass")
                        if d not in witnesses or load_bp > witnesses[d][2]:
                            witnesses[d] = (physics,key,load_bp,winner,observations[winner])
        out["stock_probes"] += len(observations)
    for witness in witnesses.values():
        out["independent_flow_cells"] += check_witness(*witness,records)
        out["independent_witnesses"] += 1
    if census:
        require(out["panels"] == 4048 and out["eligible"] == 2544, "complete series cohort")
    require(doc["summary"] == summary(plan,doc["rows"]), "recomputed cohort counts")
    return {"status":"PASS","study":marker["study"],"counts":dict(out)}


if __name__ == "__main__":
    args = arguments()
    inputs, method = bind(args.producer_root)
    marker = admit(method,args.freeze_sha256)
    doc = recorded(marker,args.study_sha256)
    audit_doc = audit(inputs,marker,doc) | {"freeze_sha256":args.freeze_sha256,"study_sha256":args.study_sha256}
    print(encode(audit_doc).decode(),end="")
