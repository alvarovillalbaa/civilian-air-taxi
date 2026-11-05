"""FND-01 versioned file handoffs with semantic manifests and all-slot counts."""

from study import ROOT, ARMS, check_freeze, encoded, sha, read, write

LIMITS = ["Hypothetical concept sensitivity only; no measured aircraft or material allowables.",
          "Unknown transition, fatigue, faulted flight and certification prevent global feasibility.",
          "No physical operation, passenger demonstration or lifecycle environmental comparison."]


def build():
    f = check_freeze("main")
    p, s = read("experiments/main-protocol.json"), read("results/main/study.json.gz")
    docs = {}
    def content_sha(path):
        from study import digest
        return digest(encoded(docs[path])) if path in docs else sha(path)
    def ref(name, path, scope="payload"):
        return {"artifact_id": "ae02-" + name, "locator": path, "sha256": content_sha(path), "hash_scope": scope}
    docs["examples/concept-dossier.json"] = {"schema": "ae02-dossier-v1", "evidence_class": "synthetic_fixture",
        "mission_payload": ref("missions", "missions/main.json"), "catalog": ref("catalog", "architectures/catalog.json"),
        "selections": s["selections"], "frontiers": s["frontiers"], "globally_feasible_aircraft": 0,
        "requirements": "docs/references/requirements.md", "limitations": LIMITS}
    paths = {"missions": "missions/main.json", "catalog": "architectures/catalog.json",
        "study": "results/main/study.json.gz", "analysis": "reports/main/analysis.json",
        "dossier": "examples/concept-dossier.json", "frontier": "reports/main/frontier.csv"}
    for name, path in paths.items():
        docs[f"results/contracts/{name}.artifact.json"] = {
            "schema_version": "0.1.0", "artifact_id": "ae02-" + name, "project_id": "AE-02",
            "artifact_type": "concept-" + name, "producer_version": "0.1.0", "payload_path": path,
            "payload_sha256": content_sha(path), "payload_schema": "urn:ae02:" + name + ":v1",
            "evidence_class": "synthetic_fixture", "units": {"mass_kg": "kg", "required_Wh": "Wh", "power_W": "W", "length_m": "m"},
            "provenance": {"source_refs": ["docs/sources/AE-02-civilian-air-taxi.md", "docs/sources/registry.json"],
                           "created_at": f["frozen_at"], "producer_revision": f["code_revision"], "parent_artifact_ids": []},
            "limitations": LIMITS}
    missions = read("missions/main.json")
    dataset = {"schema_version": "0.1.0", "dataset_id": "ae02-missions-v1", "project_id": "AE-02",
        "payload": ref("missions", paths["missions"]), "source_url": "urn:ae02:authored:missions:v1", "source_version": "1",
        "accessed_on": "2026-11-05", "evidence_class": "synthetic_fixture",
        "rights": {"status": "permission_confirmed", "basis": "Authored hypothetical fixtures in user-authorized private research",
                   "allowed_uses": ["private research", "offline reproduction"], "redistribution": "requires_review"},
        "sensitivity": "synthetic_only", "row_count": len(missions),
        "splits": [{"name": "heldout-sensitivity", "record_ids": [m["id"] for m in missions]}],
        "split_policy": {"grouping_key": "whole synthetic parameter world", "time_policy": "mission-relative seconds; no learned surrogate",
            "deduplication_policy": "pilot world 0, main worlds 1..8; pilot wind 0, main winds 4/8/12",
            "holdout_access_policy": "No parameter fitting or selection of hypotheses after main; full finite grid reported"},
        "parent_dataset_ids": [], "limitations": LIMITS}
    docs["results/contracts/dataset.json"] = dataset
    experiment = {"schema_version": "0.1.0", "experiment_id": "ae02-main-v1", "project_id": "AE-02", "study_stage": "fixture",
        "protocol_id": p["protocol_id"], "protocol_sha256": sha("experiments/main-protocol.json"),
        "code_revision": f["code_revision"], "dependency_lock_sha256": sha("environment.json"),
        "input_artifacts": [ref("missions", paths["missions"]), ref("catalog", paths["catalog"])],
        "input_manifests": [ref("mission-manifest", "results/contracts/missions.artifact.json", "manifest"),
                            ref("dataset-manifest", "results/contracts/dataset.json", "manifest")],
        "arms": [{"arm_id": arm, "kind": "classical", "configuration_ref": "experiments/main-protocol.json",
                  "configuration_sha256": sha("experiments/main-protocol.json"),
                  "budget": {"max_model_calls": 0, "max_tool_calls": 0, "max_input_tokens": 0, "max_output_tokens": 0,
                             "max_wall_time_ms": 300000, "max_spend": {"amount": 0, "currency": "EUR"}}} for arm in ARMS],
        "scenario_ids": [m["id"] for m in missions], "seed_policy": "8100+world_id", "repetitions_per_scenario": 1,
        "independent_unit": "synthetic parameter world, not independent aircraft", "split_policy": p["splits"],
        "metrics": [{"metric_id": "modeled-pass-fraction", "definition": "Nominal modeled-pass selections over all scheduled missions; unknown global constraints retained",
                     "unit": "1", "direction": "maximize", "denominator": "all scheduled missions per arm", "aggregation": "fraction"}],
        "primary_metric_id": "modeled-pass-fraction", "failure_policy": p["failure_policy"],
        "analysis_plan": p["analysis"], "stopping_rule": p["stopping"], "limitations": LIMITS}
    docs["results/contracts/experiment.json"] = experiment
    for arm in ARMS:
        rows = [r for r in s["outcomes"] if r["arm"] == arm and r["case"] == "nominal"]
        missing = sum(r["status"] == "unattempted" for r in rows)
        passed = sum(r["status"] == "pass" for r in rows)
        failed = len(rows) - missing - passed
        docs[f"results/contracts/{arm}.result.json"] = {
            "schema_version": "0.1.0", "result_id": "ae02-" + arm, "project_id": "AE-02", "experiment_id": experiment["experiment_id"],
            "arm_id": arm, "metric_id": "modeled-pass-fraction", "evidence_class": "synthetic_fixture",
            "scheduled_count": len(rows), "attempted_count": len(rows) - missing, "unattempted_count": missing,
            "unattempted_reasons": [{"reason": "no_modeled_pass_design", "count": missing}] if missing else [],
            "valid_count": passed, "failed_count": failed, "independent_unit_count": 8,
            "estimate": {"status": "reported", "value": passed / len(rows), "unit": "1", "method": "All-scheduled nominal modeled pass fraction; no flight feasibility implication"},
            "failures": [{"type": "modeled-failure", "count": failed}] if failed else [],
            "analysis_artifact": ref("analysis", paths["analysis"]), "limitations": LIMITS}
    docs["results/contracts/bundle.json"] = {"dataset": dataset, "experiment": experiment,
        "result": docs["results/contracts/joint.result.json"], "bindings": {
            "protocol": {"locator": "experiments/main-protocol.json", "sha256": sha("experiments/main-protocol.json")},
            "dependency_lock": {"locator": "environment.json", "sha256": sha("environment.json")}}}
    return docs


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser(); p.add_argument("--check", action="store_true"); a = p.parse_args()
    for path, obj in build().items():
        if a.check:
            if (ROOT / path).read_bytes() != encoded(obj): raise ValueError("export differs: " + path)
        else: write(path, obj)
    print("FND-01 handoffs reproduced")
