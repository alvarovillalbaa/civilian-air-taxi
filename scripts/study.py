"""Bounded authored fixtures, immutable freezes, complete candidate/outcome ledgers."""

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import gzip
import hashlib
import itertools
import json
from pathlib import Path
import random
import subprocess
import time

from civilian_air_taxi.model import evaluate, lighter_than_air, pareto, select

ROOT = Path(__file__).resolve().parents[1]
ABLATIONS = ("full", "no-thermal", "no-maintenance", "no-redundancy", "no-coupling")
ARMS = ("mass", "energy", "joint", "sequential")


def encoded(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def sha(path):
    return digest((ROOT / path).read_bytes())


def write(path, obj):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    b = encoded(obj)
    p.write_bytes(gzip.compress(b, mtime=0) if p.suffix == ".gz" else b)


def read(path):
    p = ROOT / path
    b = p.read_bytes()
    return json.loads(gzip.decompress(b) if p.suffix == ".gz" else b)


def catalog():
    architectures = [
        {"id": "multicopter", "lift_mechanism": "rotor", "lift_rotors": 8, "span_m": 0,
         "wing_tilt_kg": 0, "wing_area_m2": 0, "lift_drag": 1, "drag_area_m2": 1.2, "transition_s": 0},
        {"id": "lift-cruise", "lift_mechanism": "wing", "lift_rotors": 6, "span_m": 12,
         "wing_tilt_kg": 200, "wing_area_m2": 16, "lift_drag": 10, "drag_area_m2": 1.3, "transition_s": 60},
        {"id": "tilt", "lift_mechanism": "wing", "lift_rotors": 6, "span_m": 12,
         "wing_tilt_kg": 270, "wing_area_m2": 16, "lift_drag": 12, "drag_area_m2": 1.3, "transition_s": 90}]
    for a in architectures:
        a.update(schema="ae02-architecture-v1", evidence="hypothetical", redundancy="mass allowance only; no faulted-flight claim",
                 geometry="coplanar rotor ring plus separate wing screen", domain="steady hover/cruise and transition penalty only")
    materials = [
        {"id": "metal", "density_kg_m3": 2700, "modulus_Pa": 70e9, "allowable_Pa": 240e6,
         "joint_factor": .85, "joint_kg": 45, "access_kg": 25},
        {"id": "composite", "density_kg_m3": 1700, "modulus_Pa": 90e9, "allowable_Pa": 280e6,
         "joint_factor": .70, "joint_kg": 65, "access_kg": 85}]
    for m in materials:
        m.update(schema="ae02-material-v1", evidence="hypothetical", property_source="authored sensitivity values v1; no design allowables",
                 manufacturing="ideal circular tube; no laminate or process qualification", uncertainty="allowable_scale and explicit access/joint provisions")
    designs = []
    for arch, mat, battery, power, radius, wall in itertools.product(
            architectures, materials, [600, 1000, 1400], [700000, 1000000], [1.8, 2.2], [.008, .012]):
        designs.append({"id": f'd{len(designs):03}', "architecture": arch["id"], "material": mat["id"],
                        "battery_kg": battery, "power_W": power, "rotor_radius_m": radius, "wall_m": wall})
    return {"schema": "ae02-catalog-v1", "architectures": architectures, "materials": materials, "designs": designs,
            "rights": "Authored hypothetical fixtures, private research and reproduction; external source rights separate"}


def make_missions(stage):
    worlds = [0] if stage == "pilot" else list(range(1, 9))
    winds = [0] if stage == "pilot" else [4, 8, 12]
    missions = []
    for world, distance, pilot, wind in itertools.product(worlds, [20000, 50000, 100000], [0, 85], winds):
        rng = random.Random(8100 + world)
        # Synthetic mixture anchored to EASA NCC.POL.105 Table 2 (1-5 seats).
        # Mixture weights and checked-bag distribution are research assumptions.
        passenger = sum(rng.choice([86, 104]) for _ in range(4)) / 4
        missions.append({"schema": "ae02-mission-v1", "id": f'w{world}-r{distance}-p{pilot}-v{wind}',
                         "world_id": world, "distance_m": distance, "occupancy": 4,
                         "passenger_kg": passenger, "checked_bag_kg": rng.uniform(8, 18), "pilot_kg": pilot,
                         "airspeed_m_s": 50, "headwind_m_s": wind, "density_kg_m3": 1.18,
                         "ambient_K": 298 + wind / 2, "hover_s": 90, "climb_s": 120,
                         "altitude_m": 300, "reserve_s": 300, "alternate_m": 5000,
                         "pack_Wh_kg": rng.uniform(200, 260), "power_W_kg": 4500,
                         "load_factor": 2.5, "allowable_scale": 1, "cooling_scale": 1,
                         "transition_scale": 1.3, "pack_health": 1, "footprint_limit_m": 18,
                         "cg_offset_m": 0, "lost_channel": False,
                         "reserve_policy": "research-only 300s cruise +5km alternate +60s hover; no regulatory interpretation",
                         "clock": "mission relative seconds", "frame": "right-handed body x forward y right z down; beam deflection magnitude",
                         "rights": "authored hypothetical fixtures", "evidence_class": "synthetic_fixture"})
    return missions


def check_freeze(stage):
    f = read(f"experiments/{stage}-freeze.json")
    for path, expected in f["files"].items():
        if sha(path) != expected:
            raise ValueError("frozen input changed: " + path)
    return f


def freeze(stage):
    path = ROOT / f"experiments/{stage}-freeze.json"
    if path.exists():
        raise ValueError("freeze already exists; use a new protocol version")
    files = ["environment.json", "architectures/catalog.json", f"missions/{stage}.json",
             f"experiments/{stage}-protocol.json"]
    files += [str(p.relative_to(ROOT)) for folder in ["src", "scripts", "tests", "docs/sources"]
              for p in (ROOT / folder).rglob("*") if p.suffix in (".py", ".json", ".md")]
    write(path.relative_to(ROOT), {"frozen_at": datetime.now(timezone.utc).isoformat(),
          "code_revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
          "files": {p: sha(p) for p in sorted(set(files))}})


def run(stage):
    check_freeze(stage)
    c, missions = read("architectures/catalog.json"), read(f"missions/{stage}.json")
    by_arch = {a["id"]: a for a in c["architectures"]}
    by_mat = {a["id"]: a for a in c["materials"]}
    designs = {d["id"]: d for d in c["designs"]}
    ledger, outcomes, selections, frontiers = [], [], [], []
    def evaluate_one(m, d, ablation="full"):
        return evaluate(m, by_arch[d["architecture"]], d, by_mat[d["material"]], ablation)
    for m in missions:
        rows = [evaluate_one(m, d) for d in c["designs"]]
        ledger.extend(rows)
        frontiers.append({"mission_id": m["id"], "design_ids": pareto(rows)})
        # Sequential fixes the lightest dry airframe at a reference battery/power,
        # then sizes battery/power within that frozen geometry/material/architecture.
        dry = min(rows, key=lambda r: (r["mass_kg"] - r["inventory_kg"]["battery"]
                   - r["inventory_kg"]["powertrain"] - r["inventory_kg"]["cooling"], r["design_id"]))
        base = designs[dry["design_id"]]
        sequential = [r for r in rows if all(designs[r["design_id"]][k] == base[k]
                      for k in ["architecture", "material", "rotor_radius_m", "wall_m"])]
        for arm in ARMS:
            selected = select(sequential if arm == "sequential" else rows, "mass" if arm == "sequential" else arm)
            selections.append({"mission_id": m["id"], "world_id": m["world_id"], "arm": arm, "selected": selected})
            for case, changes in [("nominal", {}), ("degraded-pack", {"pack_health": .8}),
                    ("cooling-limited", {"cooling_scale": .5}), ("weak-allowable", {"allowable_scale": .7}),
                    ("low-pack-energy", {"pack_Wh_kg": 180}), ("low-power-density", {"power_W_kg": 3000}),
                    ("long-reserve", {"reserve_s": 600}), ("high-transition", {"transition_scale": 1.8}),
                    ("heavy-payload", {"passenger_kg": 110, "checked_bag_kg": 20}),
                    ("adverse-wind", {"headwind_m_s": 16}), ("shifted-CG", {"cg_offset_m": .15}),
                    ("lost-channel", {"lost_channel": True}),
                    ("combined-corner", {"pack_health": .8, "cooling_scale": .5,
                        "allowable_scale": .7, "pack_Wh_kg": 180, "ambient_K": 318})]:
                rec = {"mission_id": m["id"], "world_id": m["world_id"], "arm": arm, "case": case}
                if selected is None:
                    rec.update(status="unattempted", reason="no_modeled_pass_design", result=None)
                else:
                    modified = dict(m, **changes)
                    result = evaluate_one(modified, designs[selected])
                    rec.update(status=result["screen_status"], result=result)
                outcomes.append(rec)
        # Every candidate is re-evaluated under each ablation; re-optimize fairly.
        for ablation in ABLATIONS[1:]:
            for d in c["designs"]:
                ledger.append(evaluate_one(m, d, ablation))
    return {"schema": "ae02-study-v1", "stage": stage, "candidates": ledger, "outcomes": outcomes,
            "selections": selections, "frontiers": frontiers,
            "lta": [dict(mission_id=m["id"], **lighter_than_air(
                m["occupancy"] * (m["passenger_kg"] + m["checked_bag_kg"]) + m["pilot_kg"],
                m["distance_m"], m["headwind_m_s"])) for m in missions]}


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("command", choices=["fixtures", "freeze", "run", "replay"])
    p.add_argument("stage", choices=["pilot", "main"]); args = p.parse_args()
    if args.command == "fixtures":
        for dest, obj in [("architectures/catalog.json", catalog()), (f"missions/{args.stage}.json", make_missions(args.stage))]:
            if (ROOT / dest).exists():
                if read(dest) != obj: raise ValueError("existing fixture differs")
            else: write(dest, obj)
        write("examples/mission.json", make_missions("pilot")[0])
    elif args.command == "freeze":
        freeze(args.stage)
    else:
        started = time.monotonic()
        s = run(args.stage)
        path = f"results/{args.stage}/study.json.gz"
        if args.command == "replay":
            if read(path) != s: raise ValueError("replay mismatch")
        else:
            if (ROOT / path).exists(): raise ValueError("outcomes exist; preserve them")
            write(path, s)
            write(f"results/{args.stage}/execution.json", {"wall_s": time.monotonic() - started,
                "candidate_evaluations": len(s["candidates"]), "scheduled_outcomes": len(s["outcomes"]),
                "provider_calls": 0, "spend_EUR": 0, "measured_energy_kWh": None,
                "human_labeling_s": 0, "numerical_results": path})
        print(args.command, args.stage, len(s["candidates"]), len(s["outcomes"]))
