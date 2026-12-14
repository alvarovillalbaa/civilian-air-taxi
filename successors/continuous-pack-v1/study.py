"""Exclusive first capture, immutable source binding and exact replay."""

import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import time

import solver

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        handle.write(encoded(data))


def verify_freeze():
    frozen = json.loads((HERE / "freeze.json").read_text())
    for path, expected in frozen["files"].items():
        if sha(ROOT / path) != expected:
            raise ValueError("frozen source changed: " + path)
    return frozen


def freeze():
    paths = set(json.loads((ROOT / "experiments/main-freeze.json").read_text())["files"])
    paths.update(["experiments/main-freeze.json", "experiments/pilot-freeze.json"])
    paths.update(str(p.relative_to(ROOT)) for p in HERE.rglob("*")
                 if p.is_file() and p.suffix in (".py", ".json", ".md")
                 and p.name != "freeze.json" and "results" not in p.parts)
    write_new(HERE / "freeze.json", {"version": "ae02/continuous-pack/1.0.0",
              "files": {p: sha(ROOT / p) for p in sorted(paths)},
              "inference": "Reused exposed synthetic inputs; no untouched holdout or physical validation"})


def capture():
    verify_freeze()
    started = time.monotonic()
    catalog = json.loads((ROOT / "architectures/catalog.json").read_text())
    missions = json.loads((ROOT / "missions/main.json").read_text())
    architectures = {a["id"]: a for a in catalog["architectures"]}
    materials = {m["id"]: m for m in catalog["materials"]}
    groups = {}
    for design in catalog["designs"]:
        key = tuple(design[k] for k in ("architecture", "material", "power_W", "rotor_radius_m", "wall_m"))
        groups.setdefault(key, []).append(design)
    assert len(missions) == 144 and len(groups) == 48
    geometry = [{"id": f"g{i:02}", "design_ids": [d["id"] for d in designs],
                 "base_design": designs[0]} for i, designs in enumerate(groups.values())]
    rows, cap_sets, cap_index = [], [], {}
    counts, energy_counts = Counter(), Counter()
    legacy_pass, continuous_pass = set(), set()
    max_numeric, grid_checks, witnesses = 0, 0, 0
    for mission in missions:
        for entry in geometry:
            design = entry["base_design"]
            architecture, material = architectures[design["architecture"]], materials[design["material"]]
            collected = solver.collect(mission, architecture, design, material)
            solved = solver.solve(collected)
            cap_key = encoded({"caps": collected["caps"], "roots": solved["cap_roots"],
                               "fixed_exclusions": collected["fixed_exclusions"]})
            if cap_key not in cap_index:
                cap_index[cap_key] = len(cap_sets)
                cap_sets.append(json.loads(cap_key))
            dry, usable, alpha, beta, gamma = collected["coefficients"]
            grid = []
            for ident in entry["design_ids"]:
                old = next(d for d in catalog["designs"] if d["id"] == ident)
                result = solver.evaluate(mission, architecture, old, material)
                gross = dry + old["battery_kg"]
                energy = alpha * gross ** 1.5 + beta * gross + gamma
                max_numeric = max(max_numeric, abs(energy - result["required_Wh"]) / result["required_Wh"],
                                  abs(gross - result["mass_kg"]) / result["mass_kg"])
                assert max_numeric <= 2e-12
                energy_pass = usable * old["battery_kg"] >= energy
                other_pass = not collected["fixed_exclusions"] and all(
                    c3 * gross ** 1.5 + c2 * gross + c0 <= limit
                    for _, c3, c2, c0, limit in collected["caps"])
                assert result["checks"]["energy"] == energy_pass
                assert (result["screen_status"] == "pass") == (energy_pass and other_pass)
                grid.append(result["screen_status"])
                grid_checks += 1
            if "pass" in grid:
                legacy_pass.add(mission["id"])
            if solved["status"] == "INTERVAL":
                point = dict(design, battery_kg=solved["witness_battery_kg"])
                result = solver.evaluate(mission, architecture, point, material)
                assert result["screen_status"] == "pass", (mission["id"], entry["id"], result["violations"])
                assert result["global_feasibility"] == "insufficiently_modeled"
                continuous_pass.add(mission["id"])
                witnesses += 1
            counts[solved["status"]] += 1
            energy_counts[solved["energy"]["status"]] += 1
            row = {"mission_id": mission["id"], "geometry_id": entry["id"],
                   "coefficients": collected["coefficients"], "cap_set": cap_index[cap_key],
                   "legacy_grid_status": grid, **{k: v for k, v in solved.items() if k != "cap_roots"}}
            rows.append(row)
        if time.monotonic() - started > 180:
            raise TimeoutError("registered primary phase 180 s budget")
    assert len(rows) == 6912 and grid_checks == 20736
    return {"version": "ae02/continuous-pack/1.0.0", "scale": solver.SCALE,
            "freeze_sha256": sha(HERE / "freeze.json"), "rows": rows, "geometries": geometry,
            "cap_sets": cap_sets, "summary": {"conditions": len(rows), "status_counts": dict(counts),
            "energy_only_counts": dict(energy_counts), "old_grid_points": grid_checks,
            "native_witnesses": witnesses, "legacy_pass_missions": sorted(legacy_pass),
            "continuous_pass_missions": sorted(continuous_pass),
            "new_continuous_pass_missions": sorted(continuous_pass - legacy_pass),
            "maximum_native_relative_reconstruction_error": max_numeric},
            "physical_validation": False, "global_feasibility": "insufficiently_modeled",
            "new_untouched_holdout": False, "historical_results_changed": False}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("freeze", "capture", "audit", "replay-study", "replay-audit"))
    args = parser.parse_args()
    if args.mode == "freeze":
        freeze()
        print(json.dumps({"freeze_sha256": sha(HERE / "freeze.json")}))
        return
    target = HERE / "results" / ("study.json" if args.mode in ("capture", "replay-study") else "audit.json")
    try:
        if args.mode in ("capture", "replay-study"):
            data = capture()
        else:
            verify_freeze()
            import audit
            data = audit.audit()
        if args.mode.startswith("replay"):
            assert target.read_bytes() == encoded(data), "replay bytes differ"
        else:
            write_new(target, data)
    except Exception as error:
        failure = HERE / "results" / (args.mode + "-first-failure.json")
        if not failure.exists():
            write_new(failure, {"phase": args.mode, "error_type": type(error).__name__, "error": str(error)})
        raise
    print(json.dumps({"mode": args.mode, "status": "PASS", "sha256": sha(target),
                      "summary": data.get("summary", data)}, sort_keys=True))


if __name__ == "__main__":
    main()
