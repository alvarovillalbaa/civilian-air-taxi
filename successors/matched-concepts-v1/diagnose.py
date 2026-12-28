"""Read-only matched-context census and retained invalid-input counterexamples."""

from copy import deepcopy
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path[:0] = [str(ROOT/"src"), str(HERE)]
from matched_concepts import compare, digest, evaluate
from civilian_air_taxi import model as legacy


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run():
    protocol = json.loads((HERE/"protocol.json").read_text())
    mission = json.loads((ROOT/protocol["mission"]).read_text())
    catalog = json.loads((ROOT/protocol["catalog"]).read_text())
    architectures = {r["id"]: r for r in catalog["architectures"]}
    materials = {r["id"]: r for r in catalog["materials"]}
    contexts, scheduled = [], 0
    for ablation in protocol["scheduled_contexts"]:
        original, successor = [], []
        for design in catalog["designs"]:
            args = (mission, architectures[design["architecture"]], design,
                    materials[design["material"]], ablation)
            old, new = legacy.evaluate(*args), evaluate(*args)
            for name, value in old.items():
                if name != "schema" and new[name] != value:
                    raise AssertionError("valid calculation changed: " + name)
            original.append(old)
            successor.append(new)
        if len(successor) != protocol["designs_per_context"]:
            raise ValueError("design denominator differs")
        summaries = {objective: compare(successor, objective) for objective in ("mass", "energy", "joint")}
        for objective, summary in summaries.items():
            if (summary["selected_design_id"] != legacy.select(original, objective)
                    or summary["pareto_design_ids"] != legacy.pareto(original)):
                raise AssertionError("matched-context selection changed")
        contexts.append({"ablation": ablation, "original_ledger_sha256": digest(original),
                         "successor_result_sha256": [r["result_sha256"] for r in successor],
                         "comparisons": summaries, "all_numeric_fields_equal": True})
        scheduled += len(successor)
    if scheduled != protocol["scheduled_candidates"]:
        raise ValueError("scheduled total differs")
    design = deepcopy(next(d for d in catalog["designs"] if d["id"] == "d010"))
    architecture = architectures[design["architecture"]]
    material = materials[design["material"]]
    ordinary = legacy.evaluate(mission, architecture, design, material)
    negative = {**deepcopy(material), "joint_kg": -100}
    invalid_old = legacy.evaluate(mission, architecture, design, negative)
    try:
        evaluate(mission, architecture, design, negative)
    except ValueError as exc:
        negative_check = {"successor_refused": True, "reason": str(exc),
                          "legacy_screen_status": invalid_old["screen_status"],
                          "invalid_joint_mass_kg": invalid_old["inventory_kg"]["joints"],
                          "mass_difference_kg": invalid_old["mass_kg"]-ordinary["mass_kg"],
                          "energy_difference_Wh": invalid_old["required_Wh"]-ordinary["required_Wh"]}
    else:
        raise AssertionError("negative inventory admitted")
    shorter = {**deepcopy(mission), "distance_m": mission["distance_m"]/2}
    short_design = {**deepcopy(design), "id": "same-hardware-short-task"}
    long_new = evaluate(mission, architecture, design, material)
    short_new = evaluate(shorter, architecture, short_design, material)
    short_old = legacy.evaluate(shorter, architecture, short_design, material)
    try:
        compare([long_new, short_new], "energy")
    except ValueError as exc:
        task_check = {"successor_refused": True, "reason": str(exc),
                      "mission_labels_equal": ordinary["mission_id"] == short_old["mission_id"],
                      "distances_m": [mission["distance_m"], shorter["distance_m"]],
                      "required_Wh": [ordinary["required_Wh"], short_old["required_Wh"]],
                      "legacy_energy_selection": legacy.select([ordinary, short_old], "energy"),
                      "comparison_context_sha256": [long_new["comparison_context_sha256"],
                                                    short_new["comparison_context_sha256"]]}
    else:
        raise AssertionError("different tasks admitted into one ranking")
    files = [HERE/"matched_concepts.py", HERE/"protocol.json", HERE/"diagnose.py",
             *sorted((HERE/"tests").glob("*.py")), ROOT/protocol["mission"], ROOT/protocol["catalog"],
             ROOT/"src/civilian_air_taxi/model.py"]
    return {"protocol_id": protocol["protocol_id"], "stage": protocol["stage"],
            "scheduled_candidates": scheduled, "matched_contexts": contexts,
            "counterexamples": {"negative_joint_mass": negative_check,
                                "same_label_different_distance": task_check},
            "source_sha256": {str(p.relative_to(ROOT)): sha(p) for p in files},
            "new_independent_missions": 0, "physical_validation": False,
            "historical_study_reissued": False, "global_feasibility": "insufficiently_modeled"}


if __name__ == "__main__":
    if sys.argv[1:] not in ([], ["--check"]):
        raise SystemExit("usage: diagnose.py [--check]")
    result = run()
    if sys.argv[1:] == ["--check"]:
        if result != json.loads((HERE/"results/diagnostic.json").read_text()):
            raise SystemExit("diagnostic differs; preserve the original and use a successor")
    print(json.dumps(result, sort_keys=True, indent=2, allow_nan=False))
