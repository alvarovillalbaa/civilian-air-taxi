"""Verify late zero-stock feasibility using exact pointwise reduced power."""

import argparse
from collections import Counter
from fractions import Fraction as Q
from itertools import product
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
ROOT = OWNER.parent
PARENT = HERE.with_name("cell-trace-event-mission-v1")
RECEIPT = OWNER / "docs/results/2026/12-03/cell-trace-event-mission-verification.json"
FREEZE = HERE/"freeze.json"
OUT = HERE/"results"

sys.path.insert(0,str(PARENT))
import run_event_mission as parent
from run_event_mission import allocation,digest,encode,precharge,read,require,save,selected,timing


def bind(producer):
    plan = read(HERE/"protocol.json")
    receipt = read(RECEIPT)
    pin = plan["mission_verification_sha256"]
    require(pin == digest(RECEIPT) and receipt["byte_identical_replay"]
            and receipt["status"] == receipt["independent_audit"]["status"] == "PASS","verified mission retention parent")
    sources = receipt["files_sha256"] | {str(RECEIPT.relative_to(ROOT)):pin}
    owners = {OWNER.name:OWNER,"storage-density":producer.resolve(strict=True)}
    for path,expected in sources.items():
        repo,*rest = Path(path).parts
        root = owners[repo]
        src = root.joinpath(*rest)
        require(src.resolve() == src and src.is_relative_to(root) and digest(src) == expected,"confined verified input")
    parent_plan,inputs,_,_,method = parent.bind(producer)
    study = PARENT/"results/study.json"
    require(read(parent.FREEZE) == method and digest(parent.FREEZE) == receipt["freeze_sha256"]
            and digest(study) == receipt["study_sha256"] and plan["tail_start_s"] == parent_plan["late_window_checkpoints_s"][-1],
            "same audited final reserve window")
    files = ("README.md","protocol.json","run_zero.py")
    freeze = {"study":plan["study"],"source_sha256":sources,"files_sha256":{n:digest(HERE/n) for n in files}}
    return plan,inputs,read(study),freeze


def smallest(records,traces,span,load,mass,source_lookup,late):
    total = examined = 0
    best = None
    for i,(source,order) in enumerate(product(traces,records)):
        scan = source_lookup(source)
        for j,a,b in span(order):
            left = max(late,a)
            if left >= b:
                continue
            margin = mass*scan(left,b)-load[j]
            row = (margin,i,j,left,b)
            if best is None or row < best:
                best = row
            examined += 1
        total += 1
    require(best is not None,"complete nonempty tail")
    return best,total,examined


def evaluate(plan,inputs,previous,marker,literal=False):
    inherited,original,sources,common,old,fine,prior = inputs
    if literal:
        from audit_event_reserve import itineraries,source_table
        waves = source_table(timing.prior.binding_from(sources))
    else:
        waves = allocation.source_waves(timing.prior.binding_from(sources))
    late = Q(plan["tail_start_s"])
    rows = []
    counts = Counter()
    for (key,physics,witness,_),prior_row in zip(selected(original,sources,common,old,fine,prior),previous["rows"],strict=True):
        require(key == prior_row["case"],"same 193 fixed cases")
        names,durations,watts,trace_keys,_,cell,_,_,targets,_,kernel = physics
        mass = original["fixed_series"]*(witness["parallel"]-1)*cell
        demands = [w*Q(targets["50"]["load_bp"],10000) for w in watts]
        offset = Q(key[1])
        if literal:
            orders = itineraries(names,durations,kernel["grid_s"])
            def holds(order):
                return [(j,a,b) for a,b,j in order[0]]
            def get_minimum(trace):
                return lambda a,b:waves[trace][0](offset+a,offset+b)
        else:
            orders = precharge.ideal.layouts(names,durations,kernel["grid_s"])
            def holds(order):
                return [(j,sl[0][0],sl[-1][1]) for j,sl in order]
            def get_minimum(trace):
                return lambda a,b:waves[trace].minimum(offset+a,offset+b)
        (margin,path,phase,a,b),n,m = smallest(orders,trace_keys,holds,demands,mass,get_minimum,late)
        lo,hi = map(Q,prior_row["late_windows"]["completion"]["minimum_retention"])
        z = "passes" if margin >= 0 else "excluded"
        was = "passes" if hi == 0 else "excluded" if lo > 0 else "open"
        require(was == "open" or was == z,"retained quantitative decisions reproduced")
        counts["cases"] += 1
        counts["paths"] += n
        counts["clipped_holds"] += m
        counts[z] += 1
        counts[f"previous_{was}_now_{z}"] += 1
        rows.append({"case":key,"decision":z,"previous":was,"lowest_reduced_power_margin_W":margin,
                     "minimum_margin_path":path,"hold":names[phase],"checked_hold_s":[a,b]})
    require(counts["cases"] == plan["expected_cases"] and counts["paths"] == plan["expected_paths"],
            "complete all-case and path proof")
    return marker | {"tail_start_s":plan["tail_start_s"],"counts":dict(counts),"rows":rows}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action",choices=("seal","capture","replay","audit"))
    cli.add_argument("--producer-root",type=Path,default=ROOT/"storage-density")
    cli.add_argument("--freeze-sha256")
    cli.add_argument("--study-sha256")
    args = cli.parse_args()
    *inputs,method = bind(args.producer_root)
    if args.action == "seal":
        require(not OUT.exists(),"fresh zero-retention study")
        save(FREEZE,encode(method))
        print(digest(FREEZE))
        return
    require(read(FREEZE) == method and digest(FREEZE) == args.freeze_sha256,"pinned zero-retention method")
    marker = {"study":method["study"],"freeze_sha256":args.freeze_sha256}
    first,study = OUT/"first-attempt.json",OUT/"study.json"
    if args.action == "capture":
        OUT.mkdir()
        save(first,encode(marker))
        save(study,encode(evaluate(*inputs,marker)))
        print(digest(study))
        return
    require(read(first) == marker and digest(study) == args.study_sha256,"pinned zero-retention result")
    result = evaluate(*inputs,marker,literal=args.action=="audit")
    require(encode(result) == study.read_bytes(),"literal zero-retention decisions reproduce")
    if args.action == "audit":
        sys.stdout.buffer.write(encode({"status":"PASS","counts":result["counts"],"study_sha256":args.study_sha256}))
    else:
        print(args.study_sha256)


if __name__ == "__main__":
    main()
