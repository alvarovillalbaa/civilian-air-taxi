"""Extend the audited disconnection retention envelope to mission end."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PARENT = HERE.with_name("cell-trace-event-window-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/cell-trace-event-window-verification.json"
FREEZE = HERE / "freeze.json"
OUT = HERE / "results"

sys.path.insert(0,str(PARENT))
import run_event_window as parent
from run_event_window import allocation,digest,encode,flow_rates,observe,precharge,read,require,save,selected,stock,timing,upper_ratio

LABELS = ("600","900","completion")


def bind(producer):
    plan = read(HERE/"protocol.json")
    receipt = read(RECEIPT)
    pin = plan["early_window_verification_sha256"]
    require(pin == digest(RECEIPT) and receipt["byte_identical_replay"]
            and receipt["status"] == receipt["independent_audit"]["status"] == "PASS","verified early continuous window")
    sources = receipt["files_sha256"] | {str(RECEIPT.relative_to(ROOT)):pin}
    owners = {OWNER.name:OWNER,"storage-density":producer.resolve(strict=True)}
    for path,expected in sources.items():
        repo,*rest = Path(path).parts
        root = owners[repo]
        source = root.joinpath(*rest)
        require(source.resolve() == source and source.is_relative_to(root) and digest(source) == expected,
                "confined verified early input")
    early_plan,inputs,checkpoints,parent_freeze = parent.bind(producer)
    archive = PARENT/"results/study.json"
    require(read(PARENT/"freeze.json") == parent_freeze and digest(PARENT/"freeze.json") == receipt["freeze_sha256"]
            and digest(archive) == receipt["study_sha256"] and early_plan["event_window_s"] == [0,300],
            "same audited early window")
    files = ("README.md","protocol.json","run_event_mission.py","audit_event_mission.py")
    method = {"study":plan["study"],"source_sha256":sources,"files_sha256":{n:digest(HERE/n) for n in files}}
    return plan,inputs,checkpoints,read(archive),method


def stock_values(path,time,capacity,opening):
    if time == path.ends[-1]:
        lo,hi,_ = path.prefix[-1]
        return stock(lo,capacity,opening),stock(hi,capacity,opening),Q(0),Q(0)
    return observe(path,time,capacity,opening)


def windows(begin,mission_end):
    edges = [*map(Q,begin),mission_end]
    return list(zip(LABELS,edges[:-1],edges[1:],strict=True))


def enclose(plan,paths,capacity,opening,output):
    tolerance = Q(plan["target_retention_width"])
    horizon = paths[0].ends[-1]
    require(horizon > 900 and all(path.ends[-1] == horizon for path in paths),"same complete mission end")
    result = {}
    for label,start,stop in windows(plan["late_window_checkpoints_s"],horizon):
        best,high,witness = Q(0),Q(0),[0,start]
        splits = []
        counts = Counter()
        for index,path in enumerate(paths):
            low,_,required_output = path.suffix[0]
            require(-low[1] <= opening and low[3] <= capacity and required_output <= output,
                    "pointwise intact-retention dominance throughout the mission")
            known = {}

            def measure(time):
                nonlocal best,witness
                if time not in known:
                    values = stock_values(path,time,capacity,opening)
                    lo_a,hi_a,lo_b,hi_b = values
                    require(0 <= lo_a <= hi_a <= capacity and 0 <= lo_b <= hi_b <= capacity,
                            "ordered available and required stock")
                    known[time] = values
                    require(not lo_b or hi_a > 0,"positive stock at nonzero required lower bound")
                    candidate = lo_b/hi_a if lo_b else Q(0)
                    if candidate > best:
                        best,witness = candidate,[index,time]
                return known[time]

            leaves = [(j,max(a,start),min(b,stop)) for j,a,b in path.slots if a < stop and b > start]
            require(leaves and leaves[0][1] == start and leaves[-1][2] == stop,"whole late interval covered")
            for _,a,b in leaves:
                measure(a)
                measure(b)
            extra = []
            stack = [(j,a,b,0) for j,a,b in reversed(leaves)]
            while stack:
                j,a,b,depth = stack.pop()
                left,_,_,need_left = measure(a)
                right,_,_,need_right = measure(b)
                bound = upper_ratio(left,right,need_left,need_right,capacity,b-a,flow_rates(path,j,a,b))
                if bound > best+tolerance and depth < plan["maximum_depth_per_cell"]:
                    mid = Q(a+b,2)
                    measure(mid)
                    extra.append(mid)
                    stack.extend(((j,mid,b,depth+1),(j,a,mid,depth+1)))
                else:
                    high = max(high,bound)
                    counts["leaves"] += 1
            counts["base_cells"] += len(leaves)
            counts["point_observations"] += len(known)
            splits.append(sorted(extra))
        require(0 <= best <= high <= 1,"ordered continuous late retention enclosure")
        result[label] = {"event_interval_s":[start,stop],"minimum_retention":[best,high],"lower_witness":witness,
                         "interior_splits_s_by_path":splits,"counts":dict(counts),"width_target_met":high-best <= tolerance}
    return result


def derive_prefixes(early,late):
    values = list(map(Q,early))
    result = {"300":values}
    for name in LABELS:
        values = [max(a,Q(b)) for a,b in zip(values,late[name]["minimum_retention"],strict=True)]
        result[name] = values
    return result


def coverage(plan,bands):
    bounds = [tuple(map(Q,band)) for band in bands]
    groups = {}
    for pct in plan["retained_percent"]:
        q = Q(pct,100)
        counts = dict(feasible=0,excluded=0,open=0)
        for lo,hi in bounds:
            counts["feasible" if hi <= q else "excluded" if lo > q else "open"] += 1
        groups[str(pct)] = counts
    return {"worst_minimum_retention":list(map(max,zip(*bounds,strict=True))),"coverage":groups,
            "wider_than_target":sum(hi-lo > Q(plan["target_retention_width"]) for lo,hi in bounds)}


def summarize(plan,rows):
    result = {name:coverage(plan,(row["prefix_retention"][name] for row in rows)) for name in ("300",*LABELS)}
    result["late_windows"] = {name:coverage(plan,(row["late_windows"][name]["minimum_retention"] for row in rows))
                              for name in LABELS}
    result["timing_comparison"] = {
        "proved_stricter_after_300":sum(Q(row["late_maximum"][0]) > Q(row["prefix_retention"]["300"][1]) for row in rows),
        "proved_early_binds":sum(Q(row["late_maximum"][1]) < Q(row["prefix_retention"]["300"][0]) for row in rows),
        "proved_worst_mission_requirement_unchanged":sum(
            Q(row["late_maximum"][1]) <= Q(row["prefix_retention"]["300"][0]) for row in rows),
    }
    return result


def evaluate(plan,inputs,checkpoints,early,marker):
    inherited,original,sources,common,old,fine,prior = inputs
    waves = allocation.source_waves(timing.prior.binding_from(sources))
    rows = []
    path_count = 0
    for (key,physics,witness,archive),check,past in zip(selected(original,sources,common,old,fine,prior),
                                                        checkpoints["rows"],early["rows"],strict=True):
        require(key == check["case"] == past["case"],"same 193 precharge-dependent cases")
        paths,capacity,output = precharge.assemble(original,key,physics,witness,waves)
        opening = capacity*Q(inherited["opening_percent"],100)
        require(capacity == Q(archive["capacity_mJ"]) and output == Q(archive["output_W"])
                and opening == Q(check["opening_stock_mJ"]) and paths[0].ends[-1] == sum(physics[1]),
                "same ratings, opening and mission end")
        path_count += len(paths)
        late = enclose(plan,paths,capacity,opening,output)
        extremes = list(map(max,zip(*(late[k]["minimum_retention"] for k in LABELS),strict=True)))
        prefixes = derive_prefixes(past["minimum_retention"],late)
        rows.append({"case":key,"horizon_s":sum(physics[1]),"late_windows":late,"late_maximum":extremes,"prefix_retention":prefixes})
    require(len(rows) == plan["expected_cases"] and path_count == plan["expected_paths"],"complete retained case and path roster")
    return marker | {"selected_cases":len(rows),"paths":path_count,"rows":rows,"summary":summarize(plan,rows)}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--producer-root",type=Path,default=ROOT/"storage-density")
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind(args.producer_root)
    if args.action == "seal":
        require(not OUT.exists(),"fresh mission-length retention study")
        save(FREEZE,encode(method))
        print(digest(FREEZE))
        return
    require(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256,"pinned mission retention method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,result = OUT/"first-attempt.json",OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        save(first,encode(marker))
        data = encode(evaluate(*inputs,marker))
        save(result,data)
        print(digest(result))
        return
    require(read(first) == marker and digest(result) == args.study_sha256,"pinned mission retention result")
    if args.action == "replay":
        require(result.read_bytes() == encode(evaluate(*inputs,marker)),"byte-identical mission retention replay")
        print(args.study_sha256)
    else:
        from audit_event_mission import audit
        proof = audit(*inputs,read(result),marker)
        sys.stdout.buffer.write(encode(proof | {"study_sha256":args.study_sha256}))


if __name__ == "__main__":
    main()
