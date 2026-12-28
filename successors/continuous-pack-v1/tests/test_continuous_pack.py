import json
from pathlib import Path
import sys
import unittest
from fractions import Fraction as Q

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
import audit
import solver


class ContinuousPackControls(unittest.TestCase):
    def test_no_energy_below_linear_cost(self):
        self.assertEqual(solver.energy_interval(3, 1, 2, 2, 0)['status'], 'EMPTY')

    def test_empty_below_hover_critical(self):
        self.assertEqual(solver.energy_interval(3, 8, 2, 0, 0)['status'], 'EMPTY')

    def test_exact_hover_tangent(self):
        result = solver.energy_interval(3, 9, 2, 0, 0)
        self.assertEqual(result, {'status': 'TANGENT', 'point_s': [3, 1]})
        self.assertEqual(Q(*result['point_s']) ** 2 - 3, 6)

    def test_tangent_with_linear_and_constant_terms(self):
        self.assertEqual(solver.energy_interval(3, 13, 2, 1, 25),
                         {'status': 'TANGENT', 'point_s': [4, 1]})

    def test_two_roots_strictly_enclose_feasible_band(self):
        coefficients = (3, 10, 2, 0, 0)
        band = solver.energy_interval(*coefficients)
        self.assertEqual(band['status'], 'INTERVAL')
        audit.energy_certificate(coefficients, band)
        self.assertLess(band['roots'][0][1], band['roots'][1][0])

    def test_large_battery_can_fail_energy(self):
        # Hand arithmetic: at gross=100, required=2000 Wh, usable=970 Wh.
        self.assertLess(10 * (100 - 3) - 2 * 100 ** Q(3, 2), 0)

    def test_direct_audit_rejects_forged_root(self):
        band = solver.energy_interval(3, 10, 2, 0, 0)
        band['roots'][0] = [0, 1]
        with self.assertRaises(AssertionError): audit.energy_certificate((3, 10, 2, 0, 0), band)

    def test_exact_critical_hover_identity(self):
        result = solver.critical_energy(3, 2, 0, 0)
        self.assertEqual(result['root_s'], [3 * solver.SCALE] * 2)
        self.assertEqual(result['usable_Wh_kg'], [9, 9])

    def test_nonzero_constant_critical_identity(self):
        result = solver.critical_energy(3, 2, 1, 25)
        self.assertEqual(result['root_s'], [4 * solver.SCALE] * 2)
        self.assertEqual(result['usable_Wh_kg'], [13, 13])

    def test_exact_quadratic_cap(self):
        self.assertEqual(solver.cap_root(0, 1, 0, 16), (4 * solver.SCALE,) * 2)

    def test_cubic_cap_uses_constant_power(self):
        self.assertEqual(solver.cap_root(2, 0, 3, 19), (2 * solver.SCALE,) * 2)

    def test_nonmonotone_cap_refused(self):
        with self.assertRaises(ValueError): solver.cap_root(-1, 2, 0, 20)

    def test_empty_cap_below_parasite_power(self):
        self.assertEqual(solver.cap_root(1, 0, 20, 10), (0, 0))

    def test_full_constraints_remove_energy_band(self):
        solved = solver.solve({'coefficients': [3, 10, 2, 0, 0],
                               'caps': [['mass', 0, 1, 0, 3]], 'fixed_exclusions': []})
        self.assertEqual(solved['energy']['status'], 'INTERVAL')
        self.assertEqual(solved['status'], 'EMPTY')

    def test_fixed_geometry_exclusion_retained(self):
        solved = solver.solve({'coefficients': [3, 10, 2, 0, 0],
                               'caps': [['mass', 0, 1, 0, 100]], 'fixed_exclusions': ['footprint']})
        self.assertEqual(solved['status'], 'EMPTY')

    def test_native_energy_reconstruction(self):
        root = HERE.parents[1]
        mission = json.loads((root / 'examples/mission.json').read_text())
        catalog = json.loads((root / 'architectures/catalog.json').read_text())
        for arch in catalog['architectures']:
            design = next(d for d in catalog['designs'] if d['architecture'] == arch['id'])
            mat = next(m for m in catalog['materials'] if m['id'] == design['material'])
            fields = solver.collect(mission, arch, design, mat)
            dry, u, a, b, c = fields['coefficients']
            for battery in (333, 600, 1000, 1400, 1777):
                gross = dry + battery
                native = solver.evaluate(mission, arch, dict(design, battery_kg=battery), mat)
                self.assertAlmostEqual((a * gross ** 1.5 + b * gross + c) / native['required_Wh'], 1, places=12)


if __name__ == '__main__':
    unittest.main()
