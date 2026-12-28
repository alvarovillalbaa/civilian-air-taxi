"""Freeze and replay the static arm-compliance intersection."""

import argparse
from collections import Counter, defaultdict
from fractions import Fraction as Q
from hashlib import sha256
from itertools import product
import json
from pathlib import Path

from compliance import battery_interval, extra_shear, limits, thresholds


HERE = Path(__file__).resolve().parent
OWNER = HERE.parents[1]
RECEIPT = OWNER / "docs/results/2026/11-21/pack-loss-verification.json"
LOSS = "successors/continuous-pack-loss-v1"
NATIVE = "successors/continuous-pack-v1"
FILES = ("README.md", "protocol.json", "compliance.py", "run.py", "audit.py", "tests/test_compliance.py")


def need(condition, label):
    if not condition:
        raise ValueError(label)


def load(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encoded(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":"), default=str, allow_nan=False) + "\n").encode()


def bind(plan):
    need(digest(RECEIPT) == plan["parent_receipt_sha256"], "pinned coupled-loss receipt")
    receipt = load(RECEIPT)
    need(receipt["status"] == "PASS" and receipt["physical_validation"] is False, "accepted synthetic source")
    paths = plan["source_files_sha256"]
    for name, expected in paths.items():
        need(digest(OWNER / name) == expected, f"unchanged frozen source {name}")
    for name in ("results/study.json", "results/audit.json"):
        need(receipt["scientific_pins"][name] == paths[f"{LOSS}/{name}"], f"bound parent {name}")
    report = load(OWNER / LOSS / "results/study.json")
    audit = load(OWNER / LOSS / "results/audit.json")
    need(report["status"] == audit["status"] == "PASS"
         and report["source_profiles_sha256"] == paths[f"{LOSS}/profiles.json"]
         and report["parent_continuous_study_sha256"] == paths[f"{NATIVE}/results/study.json"],
         "parent status and exact source graph")
    return report, load(OWNER / LOSS / "profiles.json"), load(OWNER / NATIVE / "results/study.json"), receipt


def summarize(rows, role):
    counts, by_design, mission_ids = Counter(), defaultdict(Counter), set()
    width_lost = []
    for r in rows:
        outcome = r["arms"][role]
        status = outcome["status"]
        counts[status] += 1
        by_design[r["architecture"] + "/" + r["material"]][status] += 1
        if outcome["inner_kg"] is not None:
            mission_ids.add(r["mission_id"])
            inner = outcome["inner_kg"]
            width_lost.append(r["baseline_inner_kg"][1] - r["baseline_inner_kg"][0] - (inner[1] - inner[0]))
    exact_width = [x for x in width_lost if x > 0]
    return {"counts": counts, "by_concept_and_material": by_design, "certified_missions": len(mission_ids),
            "certified_mission_ids": sorted(mission_ids),
            "largest_surviving_inner_width_loss_kg": max(exact_width, default=Q(0))}


def study(plan, pin, source):
    coupled, profile_set, native, receipt = source
    scale = coupled["s_scale"]
    profiles = profile_set["profiles"]
    designs = {r["id"]: r["base_design"] for r in native["geometries"]}
    ratios = {f"{s or 'rigid'}:{j or 'rigid'}": (None if s is None else Q(s), None if j is None else Q(j))
              for s, j in product(plan["shear_ratio_kappaG_over_E"], plan["root_ratio_KthetaL_over_EI"])}
    rows = []
    source_counts = Counter()
    seen = set()
    for case in coupled["cases"]:
        profile = profiles[case["source_profile_index"]]
        j = case["parent_index"]
        ref = native["rows"][j]
        keys = ("mission_id", "geometry_id")
        need(j == profile["parent_index"] and (j, case["r_ohm_kg"]) not in seen
             and all(case[k] == profile[k] == ref[k] for k in keys) and ref["status"] == "INTERVAL",
             "unique role with matching native interval")
        seen.add((j, case["r_ohm_kg"]))
        source_counts[case["status"]] += 1
        if case["status"] != "INTERVAL_CERTIFIED":
            need(case["status"] in {"EMPTY_VOLTAGE", "EMPTY_CONVEX"}, "source exclusion type")
            continue
        d = designs[case["geometry_id"]]
        dry = Q(float.fromhex(profile["dry_kg"]))
        need(dry == Q(ref["coefficients"][0]), "same exact dry mass")
        slope, limit = next((Q(b), Q(u)) for name, a, b, c, u in native["cap_sets"][ref["cap_set"]]["caps"]
                            if name == "deflection" and a == c == 0)
        flex_gross = limit / slope
        inner = battery_interval((point["at_s"] for point in case["inner_points"]), scale, dry)
        outer = battery_interval(case["outer_s"], scale, dry)
        need(0 < outer[0] <= inner[0] < inner[1] <= outer[1]
             and dry + inner[1] <= flex_gross and 0 < slope and 0 < limit, "admitted deflection and interval bounds")
        length = 20 * limit
        diameter, wall = Q(plan["outer_diameter_m"]), Q(str(d["wall_m"]))
        need(0 < 2 * wall < diameter, "hollow circular tube")
        arms = {}
        for role, (s, r) in ratios.items():
            shear = extra_shear(diameter, wall, length, s)
            root = Q(0) if r is None else 3 / r
            arms[role] = {"shear_over_flexural": shear, "root_over_flexural": root,
                          **limits(flex_gross, dry, inner, outer, shear + root)}
        rows.append({"parent_index": j, "mission_id": case["mission_id"], "geometry_id": case["geometry_id"],
                     "r_ohm_kg": case["r_ohm_kg"], "architecture": d["architecture"], "material": d["material"],
                     "dry_kg": dry, "native_flexural_gross_cap_kg": flex_gross, "effective_arm_length_m": length,
                     "baseline_inner_kg": inner, "baseline_outer_kg": outer,
                     "extra_compliance_limit_over_flexural": thresholds(flex_gross, dry, inner, outer), "arms": arms})
    counts = receipt["scientific_counts"]
    need(len(seen) == counts["coupled_cases"] and len(rows) == counts["certified_intervals"]
         and source_counts["EMPTY_VOLTAGE"] == counts["voltage_exclusions"]
         and source_counts["EMPTY_CONVEX"] == counts["convex_exclusions"], "complete source partition")
    summaries = {role: summarize(rows, role) for role in ratios}
    need(summaries["rigid:rigid"]["certified_missions"] == counts["missions_with_mass_window"],
         "unchanged baseline mission set size")
    primary = plan["primary_shear_ratio"] + ":" + plan["primary_root_ratio"]
    return {"study": plan["study"], "freeze_sha256": pin, "source_counts": source_counts,
            "source_native_noninterval_retained": counts["old_noninterval_conditions_retained"],
            "source_missions": len({n["mission_id"] for n in native["rows"]}),
            "primary_arm": primary, "summaries": summaries, "rows": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("freeze", "capture", "replay"))
    parser.add_argument("--freeze-sha256")
    args = parser.parse_args()
    plan = load(HERE / "protocol.json")
    source = bind(plan)
    freeze = HERE / "freeze.json"
    baseline = {"study": plan["study"], "frozen_before_first_intersection": True,
                "files_sha256": {name: digest(HERE / name) for name in FILES}}
    if args.action == "freeze":
        with freeze.open("xb") as writer:
            writer.write(encoded(baseline))
        print(digest(freeze))
        return
    pin = args.freeze_sha256
    need(digest(freeze) == pin and load(freeze) == baseline, "external pin and unchanged protocol")
    out = HERE / "results"
    if args.action == "capture":
        out.mkdir()

    def retain(name, data):
        path = out / name
        body = encoded(data)
        if args.action == "capture":
            with path.open("xb") as writer:
                writer.write(body)
        else:
            need(path.read_bytes() == body, f"byte-identical replay {name}")

    retain("first-attempt.json", {"exclusive": True, "freeze_sha256": pin})
    report = study(plan, pin, source)
    retain("study.json", report)
    summary = report["summaries"][report["primary_arm"]]
    print(json.dumps({"status": "PASS", "primary_counts": summary["counts"],
                      "certified_missions": summary["certified_missions"], "study_sha256": digest(out / "study.json")}))


if __name__ == "__main__":
    main()
