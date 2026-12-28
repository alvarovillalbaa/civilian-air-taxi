"""T2: closed mass boundaries, equal transport tasks and retained failures."""

from copy import deepcopy
import json
import math
from pathlib import Path
import unittest
from unittest.mock import patch

from civilian_air_taxi.model import evaluate as old_evaluate, pareto as old_pareto, select as old_select
from matched_concepts import compare, digest, evaluate

ROOT = Path(__file__).resolve().parents[3]


def fixtures():
    catalog = json.loads((ROOT/"architectures/catalog.json").read_text())
    mission = json.loads((ROOT/"examples/mission.json").read_text())
    architectures = {row["id"]: row for row in catalog["architectures"]}
    materials = {row["id"]: row for row in catalog["materials"]}
    return mission, catalog, architectures, materials


def result(identifier="d010", changes=None, ablation="full"):
    mission, catalog, architectures, materials = fixtures()
    mission.update(changes or {})
    design = next(row for row in catalog["designs"] if row["id"] == identifier)
    return evaluate(mission, architectures[design["architecture"]], design,
                    materials[design["material"]], ablation)


class MatchedConceptTests(unittest.TestCase):
    def test_every_registered_design_retains_original_numeric_ledgers(self):
        mission, catalog, architectures, materials = fixtures()
        checked, old = [], []
        for design in catalog["designs"]:
            args = (mission, architectures[design["architecture"]], design, materials[design["material"]])
            baseline, successor = old_evaluate(*args), evaluate(*args)
            for key, value in baseline.items():
                if key != "schema":
                    self.assertEqual(successor[key], value)
            self.assertEqual(successor["legacy_result_sha256"], digest(baseline))
            self.assertTrue(all(v >= 0 for v in successor["inventory_kg"].values()))
            old.append(baseline)
            checked.append(successor)
        summary = compare(checked)
        self.assertEqual(summary["scheduled_rows"], 144)
        self.assertEqual(summary["selected_design_id"], old_select(old, "joint"))
        self.assertEqual(summary["pareto_design_ids"], old_pareto(old))

    def test_negative_joint_mass_is_rejected_before_model_evaluation(self):
        mission, catalog, architectures, materials = fixtures()
        design = next(row for row in catalog["designs"] if row["id"] == "d010")
        material = deepcopy(materials[design["material"]])
        for value in (-100, True, float("nan"), float("inf"), 10**400, None):
            material["joint_kg"] = value
            with patch("matched_concepts.legacy.evaluate") as model:
                with self.subTest(value=value), self.assertRaises(ValueError):
                    evaluate(mission, architectures[design["architecture"]], design, material)
                model.assert_not_called()

    def test_zero_declared_inventory_mass_is_explicit_not_a_negative_credit(self):
        mission, catalog, architectures, materials = fixtures()
        design = catalog["designs"][10]
        material = deepcopy(materials[design["material"]])
        material["joint_kg"] = 0
        row = evaluate(mission, architectures[design["architecture"]], design, material)
        self.assertEqual(row["inventory_kg"]["joints"], 0)
        self.assertAlmostEqual(math.fsum(row["inventory_kg"].values()), row["mass_kg"])
        self.assertEqual(row["global_feasibility"], "insufficiently_modeled")

    def test_same_label_different_distance_never_shares_a_ranking(self):
        long = result()
        short = result("d020", {"distance_m": 10000})
        self.assertEqual(long["mission_id"], short["mission_id"])
        self.assertNotEqual(long["comparison_context_sha256"], short["comparison_context_sha256"])
        with self.assertRaises(ValueError):
            compare([long, short], "energy")

    def test_weather_payload_reserve_and_technology_assumptions_are_bound(self):
        baseline = result()
        for change in ({"headwind_m_s": 4}, {"occupancy": 3}, {"reserve_s": 600},
                       {"pack_Wh_kg": 250}, {"pack_health": .8}, {"ambient_K": 305}):
            row = result("d020", change)
            with self.subTest(change=change), self.assertRaises(ValueError):
                compare([baseline, row])

    def test_ablations_cannot_be_silently_mixed(self):
        with self.assertRaises(ValueError):
            compare([result(), result("d020", ablation="no-maintenance")])

    def test_duplicate_designs_reject_and_all_failed_rows_remain_scheduled(self):
        passing, failing = result(), result("d000")
        with self.assertRaises(ValueError):
            compare([passing, deepcopy(passing)])
        summary = compare([passing, failing])
        self.assertEqual(summary["scheduled_rows"], 2)
        self.assertEqual(summary["status_counts"], {"pass": 1, "fail": 1})
        self.assertEqual(summary["selected_design_id"], passing["design_id"])
        empty = compare([failing])
        self.assertIsNone(empty["selected_design_id"])
        self.assertEqual(empty["pareto_design_ids"], [])
        self.assertEqual(compare([])["scheduled_rows"], 0)

    def test_result_tampering_and_legacy_unbound_rows_reject(self):
        original = result()
        changed = deepcopy(original)
        changed["required_Wh"] *= .1
        with self.assertRaises(ValueError):
            compare([changed])
        changed = deepcopy(original)
        changed["comparison_context"]["mission"]["distance_m"] = 1
        with self.assertRaises(ValueError):
            compare([changed])
        changed = deepcopy(original)
        changed["schema"] = "ae02-result-v1"
        with self.assertRaises(ValueError):
            compare([changed])

    def test_structural_inconsistency_is_rejected_even_with_recomputed_digest(self):
        for change in (lambda r: r.update(input_sha256=[]),
                       lambda r: r.update(physical_validation=True),
                       lambda r: r.update(screen_status="unknown"),
                       lambda r: r["comparison_context"].update(ablation=[])):
            row = result()
            change(row)
            row["result_sha256"] = digest({k: v for k, v in row.items() if k != "result_sha256"})
            with self.assertRaises(ValueError):
                compare([row])

    def test_numeric_identity_source_and_objective_rejections(self):
        mission, catalog, architectures, materials = fixtures()
        design = catalog["designs"][10]
        for change in ({"headwind_m_s": False}, {"cg_offset_m": True}, {"distance_m": 10**400}, {"id": ""}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                evaluate({**mission, **change}, architectures[design["architecture"]], design, materials[design["material"]])
        with patch("matched_concepts.LEGACY_SHA256", "0"*64), self.assertRaises(ValueError):
            result()
        with self.assertRaises(ValueError):
            compare([], "unstated-utility")

    def test_recomputed_hash_cannot_bypass_inventory_or_mass_closure(self):
        def negative_closed(row):
            row["inventory_kg"]["joints"] = -100
            row["mass_kg"] = math.fsum(row["inventory_kg"].values())
        for change in (negative_closed, lambda r: r.update(mass_kg=r["mass_kg"]-1),
                       lambda r: r["inventory_kg"].pop("joints")):
            row = result()
            change(row)
            row["result_sha256"] = digest({k: v for k, v in row.items() if k != "result_sha256"})
            with self.assertRaises(ValueError):
                compare([row])

    def test_recomputed_hash_cannot_bypass_energy_or_reserve_closure(self):
        for change in (lambda r: r.update(required_Wh=r["required_Wh"]*.1),
                       lambda r: r["segments"][0].update(energy_Wh=0),
                       lambda r: r["segments"][-1].update(reserve=False),
                       lambda r: r["segments"].pop()):
            row = result()
            change(row)
            row["result_sha256"] = digest({k: v for k, v in row.items() if k != "result_sha256"})
            with self.assertRaises(ValueError):
                compare([row])

    def test_inputs_are_unchanged_and_comparison_is_finite_json(self):
        row = result()
        before = deepcopy(row)
        summary = compare([row], "energy")
        self.assertEqual(row, before)
        json.dumps(summary, allow_nan=False)
        self.assertFalse(summary["physical_validation"])


if __name__ == "__main__":
    unittest.main()
