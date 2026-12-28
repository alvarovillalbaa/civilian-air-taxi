"""Track which nominal and robust passive concepts survive new urban stresses."""

from collections import Counter
from decimal import Decimal
from math import isclose, pi
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[1]
PLAN = json.loads((HERE / "protocol.json").read_bytes())
INPUTS = [Path(__file__).resolve(), HERE / "protocol.json"]


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def encode(data):
    return (json.dumps(data, sort_keys=True, allow_nan=False, separators=(",", ":")) + "\n").encode()


sys.path.insert(0, str(REPO / "src"))
from civilian_air_taxi.model import evaluate, G

CATALOG = REPO / "architectures/catalog.json"
MISSION = REPO / "examples/mission.json"
INPUTS.extend([CATALOG, MISSION, REPO / "src/civilian_air_taxi/model.py",
               REPO / "src/civilian_air_taxi/__init__.py"])


def audit(result, mission, area):
    def d(x):
        return Decimal(str(x))

    mass = sum(d(v) for v in result["inventory_kg"].values())
    require(isclose(float(mass), result["mass_kg"], rel_tol=1e-9), "mass sum")
    energy = sum(d(s["power_W"]) * d(s["duration_s"]) for s in result["segments"]) / 3600
    require(isclose(float(energy), result["required_Wh"], rel_tol=1e-9), "energy integral")
    require(result["reserve_Wh"] > 0 and result["global_feasibility"] == "insufficiently_modeled",
            "reserve and bounds")
    hover = result["segments"][0]["power_W"]
    lhs = (d(hover) * d(.72) * d(.92))**2 * 2 * d(mission["density_kg_m3"]) * d(area)
    require(abs(lhs / (mass * d(G))**3 - 1) <= Decimal("1e-9"), "actuator disk identity")


def assess(design, architecture, material, base, changes):
    mission = base | {k: v for k, v in changes.items() if k != "strings_remaining"}
    fraction = changes.get("strings_remaining", PLAN["strings"]) / PLAN["strings"]
    result = evaluate(mission, architecture, design, material)
    area = pi * design["rotor_radius_m"]**2 * architecture["lift_rotors"]
    audit(result, mission, area)
    margin = result["usable_Wh"] * fraction - result["required_Wh"]
    power = design["power_W"] * fraction - result["peak_W"]
    failed = list(result["violations"]) + result["unsupported"]
    if margin < 0 and "energy" not in failed:
        failed.append("string_energy")
    if power < 0 and "peak_power" not in failed:
        failed.append("string_power")
    return {"id": design["id"], "failed": failed, "margin_Wh": round(margin, 5),
            "power_margin_W": round(power, 5), "mass_kg": round(result["mass_kg"], 4),
            "footprint_m": round(result["footprint_m"], 4),
            "disk_load_N_m2": round(result["mass_kg"] * G / area, 5),
            "reserve_Wh": round(result["reserve_Wh"], 4),
            "Wh_passenger_km": round(result["Wh_per_occupied_passenger_km"], 5)}


def campaign(pilot):
    catalog = json.loads(CATALOG.read_bytes())
    original = json.loads(MISSION.read_bytes())
    materials = {m["id"]: m for m in catalog["materials"]}
    counts, rows = Counter(), []
    for km in PLAN["distances_km"]:
        base = original | dict(distance_m=km * 1000, passenger_kg=90, checked_bag_kg=10,
                               pilot_kg=80, pack_Wh_kg=PLAN["pack_Wh_kg"], id=f"urban-{km}")
        for architecture in catalog["architectures"]:
            designs = {d["id"]: d for d in catalog["designs"] if d["architecture"] == architecture["id"]}
            require(len(designs) == 48, "catalog membership")

            def trial(key, scenario):
                d = designs[key]
                return assess(d, architecture, materials[d["material"]], base, scenario)

            train = {k: {name: trial(k, scenario) for name, scenario in PLAN["train"].items()}
                     for k in designs}
            eligible = [k for k in designs if not train[k]["nominal"]["failed"]]
            robust = [k for k in eligible if all(not r["failed"] for r in train[k].values())]
            nominal_key = min(eligible, key=lambda k: (train[k]["nominal"]["Wh_passenger_km"], k),
                              default=None)
            robust_key = min(robust, key=lambda k: (-min(r["margin_Wh"] for r in train[k].values()),
                                                    train[k]["nominal"]["Wh_passenger_km"], k),
                             default=None)
            row = dict(km=km, architecture=architecture["id"], nominal_n=len(eligible),
                       robust_n=len(robust), training=train, selected={})
            for label, key in (("nominal", nominal_key), ("robust", robust_key)):
                tests = {}
                if key:
                    counts[label + "_selections"] += 1
                if not pilot:
                    for case, values in PLAN["holdout"].items():
                        trial_result = trial(key, values) if key else {"failed": ["no_design"]}
                        tests[case] = trial_result
                        status = "missing" if not key else "fail" if trial_result["failed"] else "pass"
                        counts[label + "_" + status] += 1
                    if all(not r["failed"] for r in tests.values()):
                        counts[label + "_all_pass"] += 1
                row["selected"][label] = {"id": key, "tests": tests}
            rows.append(row)
    require(len(rows) == 9, "architecture and route pairs")
    if not pilot:
        for label in ("nominal", "robust"):
            require(sum(counts[label + "_" + s] for s in ("missing", "fail", "pass")) == 45,
                    "held-out denominator")
    return {"summary": {"training_slots": len(rows) * 48 * 3, "held_out_slots": 0 if pilot else 90,
                        "counts": dict(counts)}, "groups": rows}

def main():
    parser = argparse.ArgumentParser(description=PLAN["hypothesis"])
    mode = parser.add_mutually_exclusive_group(required=True)
    for name in ("pilot", "capture", "verify"):
        mode.add_argument("--" + name, action="store_true")
    args = parser.parse_args()
    bindings = {str(f.relative_to(REPO)): digest(f) for f in INPUTS}
    data = {"study": PLAN["study"], "version": PLAN["version"], "inputs_sha256": bindings,
            "evidence": PLAN["evidence"], "pilot": campaign(True)}
    if args.pilot:
        print(json.dumps(data["pilot"]["summary"], sort_keys=True))
        return
    data["main"] = campaign(False)
    require(bindings == {str(f.relative_to(REPO)): digest(f) for f in INPUTS}, "inputs changed")
    path = HERE / "result.json"
    payload = encode(data)
    if args.capture:
        with path.open("xb") as file:
            file.write(payload)
    require(path.read_bytes() == payload, "replay differs from first capture")
    print(json.dumps(data["main"]["summary"], sort_keys=True))


if __name__ == "__main__":
    main()
