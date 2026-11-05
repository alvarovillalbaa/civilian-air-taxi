"""T2 hypothetical fixtures; conservation, benchmark and unsupported-region gates."""

from copy import deepcopy
from decimal import Decimal, localcontext
import math
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
from study import catalog, make_missions
from civilian_air_taxi.model import beam, evaluate, hover, lighter_than_air, motor, pareto, select, wing_cruise


class Invariants(unittest.TestCase):
    def setUp(self):
        c = catalog()
        self.a, self.d, self.mat = c["architectures"][0], c["designs"][0], c["materials"][0]
        self.m = make_missions("pilot")[0]

    def run_case(self, **changes):
        return evaluate(dict(self.m, **changes), self.a, self.d, self.mat)

    def test_public_openconcept_motor_case(self):
        r = motor(100000, .9, .95, 3000, 2)
        self.assertAlmostEqual(r["shaft_W"], 85500)
        self.assertAlmostEqual(r["heat_W"], 4500)
        self.assertAlmostEqual(r["mass_kg"], 35.33333333333333)
        self.assertAlmostEqual(r["shaft_W"] + r["heat_W"], r["electrical_W"])

    def test_hover_independent_momentum(self):
        # Choose induced velocity=10 m/s, rho=1, area=50 -> T=10000 N, P=100000 W.
        self.assertAlmostEqual(hover(10000, 1, 50, 1, 1), 100000)

    def test_cruise_force_work(self):
        # Drag=100 N; work over 10 km =1 MJ; at 50 m/s duration=200s.
        self.assertAlmostEqual(wing_cruise(1000, 50, 10, 1, 1) * 200, 1000000)

    def test_card_identity_rejection(self):
        bad = dict(self.d, material="other")
        with self.assertRaises(ValueError): evaluate(self.m, self.a, bad, self.mat)

    def test_beam_independent_decimal(self):
        r = beam(1000, 2, .2, .01, 70e9, 200e6)
        with localcontext() as ctx:
            ctx.prec = 40
            D = Decimal
            I = D(str(math.pi)) / 64 * (D('.2') ** 4 - D('.18') ** 4)
            stress = D(1000) * 2 * D('.1') / I
            deflection = D(1000) * 8 / (3 * D('70e9') * I)
            self.assertLess(abs(r["stress_Pa"] / float(stress) - 1), 1e-12)
            self.assertLess(abs(r["deflection_m"] / float(deflection) - 1), 1e-12)

    def test_inventory_and_segment_balance(self):
        r = self.run_case()
        self.assertAlmostEqual(sum(r["inventory_kg"].values()), r["mass_kg"])
        self.assertAlmostEqual(sum(s["power_W"] * s["duration_s"] / 3600 for s in r["segments"]), r["required_Wh"])
        self.assertAlmostEqual(r["mission_Wh"] + r["reserve_Wh"], r["required_Wh"])

    def test_unsupported_wind_never_passes(self):
        self.assertEqual(self.run_case(headwind_m_s=50)["screen_status"], "unsupported")

    def test_lost_channel_never_claims_safe(self):
        r = self.run_case(lost_channel=True)
        self.assertEqual(r["screen_status"], "unsupported")
        self.assertEqual(r["global_feasibility"], "insufficiently_modeled")

    def test_cg_unsupported(self):
        self.assertEqual(self.run_case(cg_offset_m=.2)["screen_status"], "unsupported")

    def test_autonomy_has_added_mass_and_unknown(self):
        a, b = self.run_case(pilot_kg=85), self.run_case(pilot_kg=0)
        self.assertGreater(b["inventory_kg"]["avionics"], a["inventory_kg"]["avionics"])
        self.assertIn("autonomy_assurance", b["unknown_constraints"])

    def test_degraded_pack_energy(self):
        self.assertAlmostEqual(self.run_case(pack_health=.8)["usable_Wh"], self.run_case()["usable_Wh"] * .8)

    def test_reserve_and_wind_cost_energy(self):
        r = self.run_case()
        self.assertGreater(self.run_case(reserve_s=600)["required_Wh"], r["required_Wh"])
        self.assertGreater(self.run_case(headwind_m_s=10)["required_Wh"], r["required_Wh"])

    def test_numeric_and_schema_rejections(self):
        for field, value in [("distance_m", 0), ("pack_health", 1.1), ("passenger_kg", float('nan')),
                             ("occupancy", True), ("ambient_K", float('inf'))]:
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.run_case(**{field: value})
        with self.assertRaises(ValueError): self.run_case(schema="ae02-mission-v999")

    def test_no_false_global_feasibility(self):
        self.assertIn("fatigue", self.run_case()["unknown_constraints"])
        self.assertEqual(self.run_case()["global_feasibility"], "insufficiently_modeled")

    def test_maintenance_ablation_changes_inventory(self):
        full = self.run_case()
        ablated = evaluate(self.m, self.a, self.d, self.mat, "no-maintenance")
        self.assertAlmostEqual(full["mass_kg"] - ablated["mass_kg"], self.mat["access_kg"])

    def test_pareto_and_stakeholder_selection(self):
        rows = [{"design_id": "a", "screen_status": "pass", "mass_kg": 1000, "required_Wh": 200000, "footprint_m": 10},
                {"design_id": "b", "screen_status": "pass", "mass_kg": 2000, "required_Wh": 100000, "footprint_m": 10},
                {"design_id": "c", "screen_status": "pass", "mass_kg": 3000, "required_Wh": 300000, "footprint_m": 10}]
        self.assertEqual(pareto(rows), ["a", "b"])
        self.assertEqual(select(rows, "mass"), "a")
        self.assertEqual(select(rows, "energy"), "b")
        self.assertIsNone(select([], "joint"))

    def test_lta_no_ground_progress(self):
        self.assertIsNone(lighter_than_air(500, 20000, 16)["duration_lower_bound_s"])

    def test_split_groups_disjoint(self):
        p, m = make_missions("pilot"), make_missions("main")
        self.assertFalse({x["world_id"] for x in p} & {x["world_id"] for x in m})
        self.assertFalse({x["headwind_m_s"] for x in p} & {x["headwind_m_s"] for x in m})


if __name__ == "__main__": unittest.main()
