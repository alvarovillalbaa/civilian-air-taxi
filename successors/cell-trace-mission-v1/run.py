"""Admit both evidence owners and replay the cell trace compatibility study."""

import argparse
from collections import defaultdict
import csv
from fractions import Fraction as Q
import gzip
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from screen import Waveform, bracket, phase_support, root_ticks, specific_caps


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
AE_RECEIPT = "docs/results/2026/11-25/arm-compliance-verification.json"
AE_STUDY = "successors/arm-compliance-v1/results/study.json"
AE_PROFILES = "successors/continuous-pack-loss-v1/profiles.json"
EN_RECEIPT = "docs/results/2026/11-26/stanford-power-floor-verification.json"
EN_RAW = "successors/stanford-discharge-energy-v1"
METHOD = ("README.md", "protocol.json", "screen.py", "run.py", "audit.py", "tests/test_screen.py")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def require(ok, label):
    if not ok:
        raise ValueError(label)


def checked(path, pin):
    require(digest(path) == pin, f"unchanged bound input {path.name}")
    return read(path)


def admit(plan, producer):
    aircraft = checked(OWNER / AE_RECEIPT, plan["arm_receipt_sha256"])
    require(aircraft["status"] == "PASS", "accepted compliance source")
    rows = checked(OWNER / AE_STUDY, aircraft["files_sha256"][AE_STUDY])
    profiles = checked(OWNER / AE_PROFILES, plan["load_profiles_sha256"])
    arm = plan["source_compliance_arm"]
    require(rows["primary_arm"] == arm and len(rows["rows"]) == aircraft["source"]["source_mass_windows"],
            "primary compliance cohort")
    groups = {p["parent_index"]: p for p in profiles["profiles"]}
    accepted = []
    for row in rows["rows"]:
        bounds = row["arms"][arm]
        if bounds["outer_kg"] is None:
            require(bounds["inner_kg"] is None, "retained excluded mass row")
            continue
        profile = groups[row["parent_index"]]
        require(all(row[k] == profile[k] for k in ("geometry_id", "mission_id")) and
                Q(row["dry_kg"]) == Q(float.fromhex(profile["dry_kg"])), "complete mission-design join")
        accepted.append((row, bounds, profile))
    p = aircraft["primary"]
    require(len(accepted) == p["whole_windows_preserved"] + p["windows_truncated"] and
            len({row["mission_id"] for row, _, _ in accepted}) == p["certified_missions"],
            "all and only certified compliance windows")
    cell = checked(producer / EN_RECEIPT, plan["producer_receipt_sha256"])
    require(cell["status"] == "PASS" and cell["source"]["license"] == "CC BY 4.0", "licensed trace owner")
    source = producer / EN_RAW
    manifest = checked(source / "freeze.json", cell["source"]["source_freeze_sha256"])
    spec = checked(source / "protocol.json", manifest["files_sha256"]["protocol.json"])
    tape = source / "step5.csv.gz"
    require(digest(tape) == manifest["files_sha256"][tape.name] == cell["source"]["step5_extract_sha256"],
            "unchanged publisher trace extraction")
    return accepted, cell, spec, tape


def source_traces(tape, spec, samples):
    names = {(model, cell, temp, rate): f"{model}_k{cell}_{rate}C_{temp:02d}degC.xlsx"
             for model, cell, temp, rate in product(spec["models"], spec["cells"], spec["ambient_c"],
                                                    spec["label_rates_c"])}
    traces = defaultdict(list)
    with gzip.open(tape, "rt", encoding="ascii", newline="") as source:
        for row in csv.DictReader(source):
            traces[row["workbook"]].append((Q(row["step_s"]), Q(row["voltage_v"]), -Q(row["current_a"])))
    require(set(names.values()) == traces.keys() and sum(map(len, traces.values())) == samples,
            "all distinct registered traces and native samples")
    return {key: traces[name] for key, name in names.items()}


def phases(profile):
    return tuple((tuple(Q(float.fromhex(x)) for x in (a, b, c)), Q(float.fromhex(dt)))
                 for _, a, b, c, dt in profile["segments"] if float.fromhex(dt) > 0)


def mass_brackets(dry, bounds, scale):
    lo, hi = [root_ticks(dry + Q(x), scale) for x in bounds["inner_kg"]]
    ol, oh = [root_ticks(dry + Q(x), scale) for x in bounds["outer_kg"]]
    inner, outer = (lo[1], hi[0]), (ol[0], oh[1])
    require(outer[0] <= inner[0] <= inner[1] <= outer[1] and Q(outer[0], scale)**2 > dry,
            "confirmed root mass search window")
    return inner, outer


def capacities(plan, admitted, cell, spec, tape):
    traces = source_traces(tape, spec, cell["source"]["samples"])
    half = Q(str(cell["primary"]["voltage_offset_halfwidth_V"]))
    cutoff = Q(str(cell["primary"]["cutoff_V"]))
    waves = {}
    for key, trace in traces.items():
        mass = Q(str(spec["models"][key[0]]["listed_mass_kg"]))
        require(len(trace) >= 2 and all(0 < right[0] - left[0] <= Q(str(spec["maximum_check_gap_s"]))
                                       for left, right in zip(trace, trace[1:])) and
                all(v > half and current > 0 for _, v, current in trace), "positive chronological trace")
        waves[key] = [Waveform(trace, mass, shift, cutoff) for shift in (-half, half)]
    all_capacities = {}
    for _, _, profile in admitted:
        durations = tuple(dt for _, dt in phases(profile))
        for clock in plan["clock_arms"]:
            key = (durations, clock)
            if key not in all_capacities:
                domains = phase_support(durations, clock == "every_order")
                horizon = sum(durations)
                all_capacities[key] = {name: [specific_caps(wave, horizon, domains) for wave in variants]
                                       for name, variants in waves.items()}
    return all_capacities


def alternatives(caps, spec, model, temp, cell_fraction):
    common, optimistic = {}, {}
    for rate in spec["label_rates_c"]:
        downward = []
        for cell in spec["cells"]:
            low, high = caps[model, cell, temp, rate]
            downward.append(low)
            if high is not None:
                optimistic[cell, rate] = tuple(cell_fraction * value for value in high)
        if all(x is not None for x in downward):
            common[rate,] = tuple(cell_fraction * min(phase) for phase in zip(*downward, strict=True))
    return common, optimistic


def envelope(choices, dry, curves, inside, outside, root_scale, fraction_scale):
    if not choices:
        return {"bounds_bp": [0, 0], "root_mass_witness": None, "trace_choice": None, "eligible": 0}
    results = {key: bracket(dry, curves, caps, inside, outside, root_scale, fraction_scale)
               for key, caps in choices.items()}
    winner = max(results, key=lambda key: (results[key][0], results[key][1], key))
    lower, _, witness = results[winner]
    return {"bounds_bp": [lower, max(row[1] for row in results.values())],
            "root_mass_witness": witness, "trace_choice": list(winner), "eligible": len(results)}


def summary(rows, fraction_scale):
    result = {}
    for tag in rows[0]["arms"]:
        measures = {}
        for comparator in ("all_cells", "best_cell"):
            variants = [(row["parent_index"], row["arms"][tag][comparator]) for row in rows]
            counts = [a["bounds_bp"] for _, a in variants]
            best = max(variants, key=lambda item: item[1]["bounds_bp"])
            measures[comparator] = {
                "maximum_bracket_bp": [best[1]["bounds_bp"][0], max(hi for _, hi in counts)],
                "best_witness_parent_index": best[0],
                "full_demand_passes": sum(lo == fraction_scale for lo, _ in counts),
                "full_demand_excluded": sum(hi < fraction_scale for _, hi in counts),
                "no_recorded_horizon": sum(a["eligible"] == 0 for _, a in variants),
                "positive_lower": sum(lo > 0 for lo, _ in counts),
            }
        result[tag] = measures
    return result


def compute(plan, pin, admitted, cell, spec, tape):
    caps = capacities(plan, admitted, cell, spec, tape)
    scale, unit = plan["root_mass_ticks_per_unit"], plan["fraction_ticks_per_unit"]
    factor = Q(plan["active_cell_mass_fraction"])
    result = []
    for row, bounds, profile in admitted:
        dry = Q(row["dry_kg"])
        curves, times = zip(*phases(profile), strict=True)
        inside, outside = mass_brackets(dry, bounds, scale)
        arms = {}
        for clock, temp, model in product(plan["clock_arms"], spec["ambient_c"], sorted(spec["models"])):
            a, b = alternatives(caps[times, clock], spec, model, temp, factor)
            arms[f"{clock}/{temp}/{model}"] = {
                name: envelope(choices, dry, curves, inside, outside, scale, unit)
                for name, choices in (("all_cells", a), ("best_cell", b))
            }
        result.append({k: row[k] for k in ("parent_index", "mission_id", "geometry_id", "architecture")} |
                      {"arms": arms})
    return {"study": plan["study"], "freeze_sha256": pin, "rows": result,
            "summary": summary(result, unit), "distinct_phase_ledger_order_arms": len(caps)}


def manifest(plan):
    return {"study": plan["study"], "before_first_cross_repository_fit": True,
            "files_sha256": {name: digest(HERE / name) for name in METHOD}}


def verify(plan, pin):
    path = HERE / "freeze.json"
    require(digest(path) == pin and read(path) == manifest(plan), "external pin and unchanged study method")


def marker(plan, pin):
    return encode({"exclusive": True, "study": plan["study"], "freeze_sha256": pin})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--producer-root", required=True, type=Path)
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = read(HERE / "protocol.json")
    sources = admit(plan, args.producer_root)
    if args.action == "freeze":
        path = HERE / "freeze.json"
        with path.open("xb") as writer:
            writer.write(encode(manifest(plan)))
        print(digest(path))
        return
    pin = args.freeze_sha256
    verify(plan, pin)
    results = HERE / "results"
    first = results / "first-attempt.json"
    outcome = results / "study.json"
    if args.action == "capture":
        results.mkdir()
        with first.open("xb") as writer:
            writer.write(marker(plan, pin))
        encoded = encode(compute(plan, pin, *sources))
        with outcome.open("xb") as writer:
            writer.write(encoded)
    else:
        require(first.read_bytes() == marker(plan, pin), "unchanged capture marker")
        require(outcome.read_bytes() == encode(compute(plan, pin, *sources)), "byte-identical study replay")
    print(json.dumps({"status": "PASS", "study_sha256": digest(outcome)}))


if __name__ == "__main__":
    main()
