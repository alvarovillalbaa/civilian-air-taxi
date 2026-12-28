"""Extend the frozen mission screen with a pinned measured rate."""

import argparse
from collections import Counter, defaultdict
import csv
from fractions import Fraction as Q
from functools import cache
import gzip
from itertools import pairwise, product
import json
from pathlib import Path
import sys

from thermal import surface_limit


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
BASE = HERE.with_name("cell-trace-mission-v1")
BASE_RECEIPT = OWNER / "docs/results/2026/11-26/cell-trace-mission-verification.json"
EN_2C = "docs/results/2026/11-27/stanford-intermediate-rate-verification.json"
EN_THERMAL = "docs/results/2026/11-27/stanford-electrothermal-prefix-verification.json"
EN_2C_EXTRACT = "successors/stanford-intermediate-rate-v1/step5-2c.csv.gz"
EN_2C_SOURCE = "successors/stanford-intermediate-rate-v1/source-readback.json"
METHOD = ("README.md", "protocol.json", "thermal.py", "run_rates.py", "audit_rates.py", "tests/test_rates.py")
sys.path.insert(0, str(BASE))
import run as prior
from run import checked, digest, encode, read, require
from screen import Waveform, phase_support, specific_caps
sys.path.pop(0)


def bind(plan, producer):
    readback = checked(BASE_RECEIPT, plan["previous_consumer_receipt_sha256"])
    require(readback["status"] == "PASS", "verified prior consumer")
    for f,pin in readback["files_sha256"].items():
        require(digest(OWNER/f) == pin, f"previous consumer bytes {f}")
    original_plan = read(BASE/"protocol.json")
    prior.verify(original_plan, readback["freeze_sha256"])
    require((BASE/"results/first-attempt.json").read_bytes() == prior.marker(original_plan, readback["freeze_sha256"]),
            "previous exclusive first attempt")
    windows, old_producer, spec, source = prior.admit(original_plan, producer)
    old_record = read(BASE/"results/study.json")
    new_producer = checked(producer/EN_2C, plan["producer_2c_receipt_sha256"])
    thermal = checked(producer/EN_THERMAL, plan["producer_thermal_receipt_sha256"])
    doi = readback["sources"]["publisher_doi"]
    require(new_producer["status"] == thermal["status"] == "PASS"
            and new_producer["source"]["dataset_doi"] == doi
            and new_producer["source"]["license"] == readback["sources"]["publisher_license"]
            and new_producer["source"]["rate_labels_C"] == [1,2,3]
            and new_producer["source"]["chamber_C"] == spec["ambient_c"]
            and new_producer["source"]["registered_specimens"] == 18
            and new_producer["source"]["verified_new_workbooks"] == 36, "same archive and 2C cohort")
    path = producer/EN_2C_EXTRACT
    source_evidence = checked(producer/EN_2C_SOURCE, new_producer["files_sha256"][EN_2C_SOURCE])
    require(digest(path) == new_producer["files_sha256"][EN_2C_EXTRACT] == source_evidence["export_sha256"]
            and source_evidence["sample_count"] == new_producer["source"]["new_step5_samples"]
            and source_evidence["existing_1C_and_3C_release_records_matched"] == 72,
            "same paired producer trace extract")
    shift = Q(plan["independent_surface_sensor_halfwidth_K"])
    require(Q(str(thermal["primary"]["independent_surface_reading_error_halfwidth_K"])) == shift,
            "same producer surface-error convention")
    half = Q(str(old_producer["primary"]["voltage_offset_halfwidth_V"]))
    cutoff = Q(str(old_producer["primary"]["cutoff_V"]))
    return original_plan, windows, old_record, spec, (
        (source, (1,3), old_producer["source"]["samples"]), (path,(2,),source_evidence["sample_count"])
    ), (cutoff, half, 2*shift, Q(plan["surface_rise_allowance_K"]))


def traces_from(path, spec, rates, samples):
    expected = {f"{m}_k{k}_{r}C_{temp:02d}degC.xlsx": (m,k,temp,r)
                for m,k,temp,r in product(spec["models"],spec["cells"],spec["ambient_c"],rates)}
    traces = defaultdict(list)
    with gzip.open(path,"rt",encoding="ascii",newline="") as f:
        reader = csv.DictReader(f)
        require(reader.fieldnames == ["workbook","step_s","voltage_v","current_a","surface_c"], "measured trace schema")
        for row in reader:
            values = [Q(row[name]) for name in ("step_s","voltage_v","current_a","surface_c")]
            t,v,i,surface = values
            require(row["workbook"] in expected and t >= 0 and v > Q("0.025") and i < 0,
                    "admissible loaded trace sample")
            traces[expected[row["workbook"]]].append((t,v,-i,surface))
    require(set(traces) == set(expected.values()) and sum(map(len,traces.values())) == samples,
            "matched rate identities and sample count")
    maximum_gap = Q(str(spec["maximum_check_gap_s"]))
    for tape in traces.values():
        require(len(tape) > 1 and all(0 < b[0]-a[0] <= maximum_gap for a,b in pairwise(tape)),
                "monotone sample clock and gap bound")
    return traces


def manifest(plan):
    return {"study": plan["study"], "before_first_measured_2C_mission_screen": True,
            "files_sha256": {f:digest(HERE/f) for f in METHOD}}


def verify(plan, pin):
    path = HERE/"freeze.json"
    require(digest(path) == pin and read(path) == manifest(plan), "external pin and exact method")


def summary(rows, field, unit):
    views = [{"parent_index": r["parent_index"], "arms": r[field]} for r in rows]
    answer = prior.summary(views,unit)
    for tag in answer:
        for name, info in answer[tag].items():
            info["winning_rate_counts_on_positive_fraction"] = dict(Counter(
                str(row["arms"][tag][name]["trace_choice"][-1]) for row in views if row["arms"][tag][name]["bounds_bp"][0] > 0))
    return answer


def solve(plan, binding, pin):
    config, windows, old, spec, inputs, (cutoff, voltage, shift, budget) = binding
    waves = {}
    for path, rates, total in inputs:
        for key, tape in traces_from(path,spec,rates,total).items():
            mass = Q(str(spec["models"][key[0]]["listed_mass_kg"]))
            raw = [row[:3] for row in tape]
            waves[key] = tuple((Waveform(raw,mass,s*voltage,cutoff),surface_limit(tape,budget,-s*shift)) for s in (-1,1))
    spec = spec | {"label_rates_c":[1,2,3]}
    factor = Q(config["active_cell_mass_fraction"])
    unit, scale = config["fraction_ticks_per_unit"], config["root_mass_ticks_per_unit"]

    @cache
    def caps(times, clock):
        domains = phase_support(times,clock=="every_order")
        horizon = sum(times)
        electric, thermal = {}, {}
        for key, variants in waves.items():
            observed = tuple(specific_caps(w,horizon,domains) for w,_ in variants)
            electric[key] = observed
            thermal[key] = tuple(c if horizon <= stop else None for c,(_,stop) in zip(observed,variants,strict=True))
        return electric, thermal

    rows, parity = [],0
    for (row, bounds, profile), original in zip(windows,old["rows"],strict=True):
        who = {k:row[k] for k in ("parent_index","mission_id","geometry_id","architecture")}
        require(all(original[k] == v for k,v in who.items()),"same prior mass window and mission")
        dry = Q(row["dry_kg"])
        curves,times = zip(*prior.phases(profile),strict=True)
        inside,outside = prior.mass_brackets(dry,bounds,scale)
        electric_rows, thermal_rows = {}, {}
        for clock,temp,model in product(config["clock_arms"],spec["ambient_c"],sorted(spec["models"])):
            tag = f"{clock}/{temp}/{model}"
            main, restricted = caps(times,clock)
            a,b = prior.alternatives(main,spec,model,temp,factor)
            c,d = prior.alternatives(restricted,spec,model,temp,factor)
            electric_rows[tag],thermal_rows[tag] = {},{}
            for name, choices, joint in (("all_cells",a,c),("best_cell",b,d)):
                original_rates = {k:v for k,v in choices.items() if k[-1] != 2}
                args = dry,curves,inside,outside,scale,unit
                control = prior.envelope(original_rates,*args)
                require(control == original["arms"][tag][name], "exact inherited 1C and 3C calculation")
                parity += 1
                expanded = control if choices == original_rates else prior.envelope(choices,*args)
                electric_rows[tag][name] = expanded
                thermal_rows[tag][name] = expanded if choices == joint else prior.envelope(joint,*args)
        rows.append(who | {"electrical":electric_rows,"surface_5K":thermal_rows})
    return {"study":plan["study"],"freeze_sha256":pin,"rows":rows,"rate_labels_C":[1,2,3],
            "surface_rise_allowance_K":str(budget),"prior_electrical_checks":parity,
            "distinct_phase_ledger_order_arms":caps.cache_info().currsize,
            "summary":{field:summary(rows,field,unit) for field in ("electrical","surface_5K")}}


def save(path, data):
    with path.open("xb") as f:
        f.write(data)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("seal","capture","replay"))
    parser.add_argument("--freeze-sha256")
    parser.add_argument("--producer-root",type=Path,required=True)
    args = parser.parse_args()
    plan = read(HERE/"protocol.json")
    binding = bind(plan,args.producer_root)
    folder = HERE/"results"
    if args.action=="seal":
        require(not folder.exists(),"unattempted version")
        save(HERE/"freeze.json",encode(manifest(plan)))
        print(digest(HERE/"freeze.json"))
        return
    pin = args.freeze_sha256
    verify(plan,pin)
    first = encode({"exclusive":True,"study":plan["study"],"freeze_sha256":pin})
    marker, study = folder/"first-attempt.json",folder/"study.json"
    if args.action=="capture":
        folder.mkdir()
        save(marker,first)
        save(study,encode(solve(plan,binding,pin)))
    else:
        require(marker.read_bytes()==first,"exclusive first attempt")
        require(study.read_bytes()==encode(solve(plan,binding,pin)),"byte-identical replay")
    print(json.dumps({"status":"PASS","study_sha256":digest(study)}))


if __name__=="__main__":
    main()
