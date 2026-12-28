"""T1 analytic identities and T2 invented continuum/forgery controls."""
from decimal import Decimal as D, localcontext
from fractions import Fraction as F
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(HERE))
import audit
import kernel
import record


def protocol():
    p = record.load(HERE/'protocol.json')
    p['cards'] = dict(p['cards'], OCV_V='10', V_min_V='6', c_J_kgK='100', g_W_kgK='1')
    return p


def fixture(usable=100, ambient=300, coefficients=(0., 12., 0.), duration=100.):
    return {'dry_kg': (4.).hex(), 'usable_Wh_kg': float(usable).hex(), 'ambient_K': float(ambient).hex(),
            'native_inner_s_2pow32': [3*2**32, 8*2**32], 'native_outer_s_2pow32': [3*2**32, 8*2**32],
            'segments': [['invented', *[float(v).hex() for v in coefficients], float(duration).hex()]]}


class AnalyticControls(unittest.TestCase):
    def test_specific_power_and_quotient_derivative(self):
        data = kernel.profile(fixture())
        _, p, derivative, _ = kernel.powers(data, F(4))[0]
        self.assertEqual(p, 16)
        self.assertEqual(derivative, -F(8, 3))
        self.assertEqual(audit.demand(audit.data(fixture()), F(4))[0][:2], (p, derivative))

    def test_work_joule_and_thermal_analytic_solution(self):
        p = protocol()
        raw = fixture(usable=1)
        first, first_d = kernel.point(kernel.profile(raw), F(1), 4*kernel.GRID, p)
        second, second_d = audit.point(audit.data(raw), F(1), 4*kernel.GRID, p)
        expected_chemical = -F(4, 9)
        for values in [first, second]:
            self.assertLessEqual(values['chemical'][0], expected_chemical)
            self.assertGreaterEqual(values['chemical'][1], expected_chemical)
        with localcontext() as c:
            c.prec = 90
            temperature = D(4)*(1-(-D(1)).exp())/30-1
            for values in [first, second]:
                lo, hi = [D(x.numerator)/D(x.denominator) for x in values['thermal']]
                self.assertLessEqual(lo, temperature)
                self.assertGreaterEqual(hi, temperature)
        for derivatives in [first_d, second_d]:
            exact = -F(40, 9)*F(100, 3600)
            self.assertLessEqual(derivatives['chemical'][0], exact)
            self.assertGreaterEqual(derivatives['chemical'][1], exact)

    def test_square_root_exact_and_irrational_controls(self):
        for value in [F(0), F(4), F(2), F(2, 3)]:
            for bounds in [kernel.BASE.sqrt_interval(value, 70), audit.square_root(value)]:
                self.assertLessEqual(bounds[0]**2, value)
                self.assertGreaterEqual(bounds[1]**2, value)

    def test_decay_covers_zero_one_six(self):
        with localcontext() as c:
            c.prec = 90
            for x in [F(0), F(1), F(6)]:
                actual = (-D(x.numerator)/D(x.denominator)).exp()
                for bounds in [kernel.BASE.decay(x), audit.exponential(x)]:
                    lo, hi = [D(v.numerator)/D(v.denominator) for v in bounds]
                    self.assertLessEqual(lo, actual)
                    self.assertGreaterEqual(hi, actual)

    def test_decay_outside_declared_support_refuses(self):
        for x in [F(-1), F(7)]:
            with self.assertRaises(ValueError):
                kernel.BASE.decay(x)
            with self.assertRaises(AssertionError):
                audit.exponential(x)

    def test_lexical_hex_extremes_and_signed_zero(self):
        for value in [0., -0., .1, -3., float.fromhex('0x0.0000000000001p-1022'), float.fromhex('0x1.fffffffffffffp+1023')]:
            self.assertEqual(audit.hexadecimal(value.hex()), F(*value.as_integer_ratio()))
        for token in ['nan', 'inf', '1.0', '0x1p+1', '0x1.0000000000000p+9999']:
            with self.assertRaises(AssertionError):
                audit.hexadecimal(token)

    def test_zero_duration_excluded_without_peak_imposition(self):
        raw = fixture()
        raw['segments'].append(['zero', (1e20).hex(), (0.).hex(), (0.).hex(), (0.).hex()])
        self.assertEqual(len(kernel.profile(raw)['segments']), 1)
        self.assertEqual(len(audit.data(raw)['segments']), 1)

    def test_negative_load_coefficient_refuses(self):
        with self.assertRaises(AssertionError):
            kernel.profile(fixture(coefficients=(-1., 0., 0.)))

    def test_mass_domain_refuses_singular_point(self):
        for s in [F(0), F(2)]:
            with self.assertRaises(AssertionError):
                kernel.powers(kernel.profile(fixture()), s)
            with self.assertRaises(AssertionError):
                audit.demand(audit.data(fixture()), s)


class ContinuumControls(unittest.TestCase):
    def test_voltage_interval_and_resistance_no_go(self):
        p, raw = protocol(), fixture()
        self.assertEqual(kernel.voltage(kernel.profile(raw), F(1), p), {'inner_s': [3*kernel.GRID, 8*kernel.GRID], 'outer_s': [3*kernel.GRID, 8*kernel.GRID]})
        self.assertEqual(audit.voltage_bounds(audit.data(raw), F(1), p), [3*kernel.GRID, 8*kernel.GRID])
        row = kernel.solve(kernel.profile(raw), F(10), p)
        self.assertEqual(row['status'], 'EMPTY_VOLTAGE')
        audit.verify_case(row, raw, F(10), p)

    def test_full_interval_certified_without_grid_sampling_claim(self):
        p, raw = protocol(), fixture()
        row = kernel.solve(kernel.profile(raw), F(1), p)
        self.assertEqual(row['status'], 'INTERVAL_CERTIFIED')
        self.assertLessEqual(max(map(F, row['boundary_gaps_kg'])), F('1/10000'))
        self.assertEqual(audit.verify_case(row, raw, F(1), p)['inner_points'], 2)

    def test_chemical_entire_continuum_exclusion(self):
        p, raw = protocol(), fixture(usable=.01)
        row = kernel.solve(kernel.profile(raw), F(1), p)
        self.assertEqual(row['status'], 'EMPTY_CONVEX')
        self.assertFalse(row['inner_points'])
        audit.verify_case(row, raw, F(1), p)

    def test_cubic_voltage_and_chemical_boundaries(self):
        p, raw = protocol(), fixture(usable=1, coefficients=(4., 0., 0.))
        row = kernel.solve(kernel.profile(raw), F(1), p)
        self.assertEqual(row['status'], 'INTERVAL_CERTIFIED')
        self.assertLess(row['outer_s'][1], 8*kernel.GRID)
        audit.verify_case(row, raw, F(1), p)

    def test_thermal_branch_support_survives_order_changes(self):
        p, raw = protocol(), fixture()
        p['cards'].update(OCV_V='20', V_min_V='12')
        raw['segments'] = [[name, *[float(v).hex() for v in coefficients], float(dt).hex()]
                           for name, coefficients, dt in [('a', (4, 0, 0), 10), ('b', (0, 18, 0), 30), ('c', (1, 0, 50), 80)]]
        values = kernel.profile(raw)
        margins, derivatives = kernel.point(values, F(1), 4*kernel.GRID, p)
        domain = [3*kernel.GRID, 8*kernel.GRID]
        for gate in ['chemical', 'thermal']:
            line = kernel.support(4*kernel.GRID, gate, margins[gate], derivatives[gate], domain)
            for at in [3, 4, 5, 6, 7, 8]:
                other, _ = audit.point(audit.data(raw), F(1), at*kernel.GRID, p)
                bound = F(line['intercept']+line['slope']*at, kernel.SUPPORT)
                self.assertLessEqual(bound, other[gate][0])

    def test_query_limit_retains_partial(self):
        p, raw = protocol(), fixture()
        p['maximum_queries_per_case'] = 1
        row = kernel.solve(kernel.profile(raw), F(1), p)
        self.assertEqual(row['status'], 'INTERVAL_PARTIAL')
        audit.verify_case(row, raw, F(1), p)

    def test_affine_support_is_global_for_analytic_convex_function(self):
        proof = kernel.support(3*kernel.GRID, 'chemical', [F(0), F(0)], [F(-2), F(-2)], [2*kernel.GRID, 8*kernel.GRID])
        self.assertEqual([proof['slope'], proof['intercept']], [-2*kernel.SUPPORT, 6*kernel.SUPPORT])
        for s in [F(2), F(3), F(4), F(8)]:
            line = F(proof['slope'], kernel.SUPPORT)*s+F(proof['intercept'], kernel.SUPPORT)
            self.assertLessEqual(line, (s-4)**2-1)

    def test_positive_constant_support_certifies_empty(self):
        proof = kernel.support(4*kernel.GRID, 'thermal', [F(1), F(1)], [F(0), F(0)], [3*kernel.GRID, 8*kernel.GRID])
        self.assertEqual(kernel.cut([3*kernel.GRID, 8*kernel.GRID], proof), [1, 0])

    def test_halfline_cuts_round_outward(self):
        for a, b in [(3, -10), (-3, 10)]:
            result = kernel.cut([0, 10*kernel.GRID], {'slope': a, 'intercept': b})
            boundary = F(10, 3)*kernel.GRID
            self.assertGreaterEqual(result[1], boundary) if a > 0 else self.assertLessEqual(result[0], boundary)

    def test_forged_inner_margin_refuses(self):
        p, raw = protocol(), fixture()
        row = kernel.solve(kernel.profile(raw), F(1), p)
        row['inner_points'][0]['margins']['chemical'] = [0, 0]
        with self.assertRaises(AssertionError):
            audit.verify_case(row, raw, F(1), p)

    def test_forged_optimistic_outer_refuses(self):
        p, raw = protocol(), fixture()
        row = kernel.solve(kernel.profile(raw), F(1), p)
        row['outer_s'][0] += 1
        with self.assertRaises(AssertionError):
            audit.verify_case(row, raw, F(1), p)

    def test_forged_support_refuses(self):
        p, raw = protocol(), fixture(usable=.01)
        row = kernel.solve(kernel.profile(raw), F(1), p)
        self.assertTrue(row['supports'])
        row['supports'][0]['intercept'] += 10**18
        with self.assertRaises(AssertionError):
            audit.verify_case(row, raw, F(1), p)


if __name__ == '__main__':
    unittest.main()
