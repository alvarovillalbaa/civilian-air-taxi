"""Exposed T2circuit/order controls,not registered aircraft outcomes."""
from copy import deepcopy
from fractions import Fraction as Q
from itertools import permutations
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common
import kernel
import audit


class PackLoadControls(unittest.TestCase):
    def setUp(self):
        self.protocol = common.load(common.HERE/'protocol.json')
        self.inputs = dict(common.load(common.HERE/'inputs.json'), open_circuit_V='10', minimum_terminal_V='7',
                           temperature_cap_K='400', heat_capacity_J_kgK='100', ambient_conductance_W_kgK='1')
        self.profile = {'mass_kg': 2., 'available_Wh': 1., 'ambient_K': 300.,
                        'segments': [['low', 2., 10., False], ['high', 32., 10., False], ['middle', 10., 20., True]]}

    def test_exact_circuit(self):
        h = kernel.hold(Q(16), Q(1), Q(10), self.protocol)
        self.assertEqual(h['voltage'], [8, 8]); self.assertEqual(h['heat_W_kg'], [4, 4]); self.assertEqual(h['chemical_W_kg'], [20, 20])

    def test_independent_voltage_sign_bracket(self):
        h = audit.circuit(Q(16), Q(1), Q(10))
        self.assertEqual(h['voltage'], (8, 8)); self.assertEqual(h['heat'], (4, 4))

    def test_fold_and_overload_have_no_strict_branch(self):
        for p in (Q(25), Q(26)):
            self.assertIsNone(kernel.hold(p, Q(1), Q(10), self.protocol))
            self.assertIsNone(audit.circuit(p, Q(1), Q(10)))

    def test_zero_current(self):
        h = kernel.hold(Q(0), Q(1), Q(10), self.protocol)
        self.assertEqual(h['voltage'], [10, 10]); self.assertEqual(h['heat_W_kg'], [0, 0])

    def test_lossless_control(self):
        h = kernel.hold(Q(40), Q(0), Q(10), self.protocol)
        self.assertEqual(h['voltage'], [10, 10]); self.assertEqual(h['chemical_W_kg'], [40, 40])

    def test_negative_demand_refused(self):
        with self.assertRaises(ValueError):
            kernel.hold(Q(-1), Q(1), Q(10), self.protocol)

    def test_square_root_certificate(self):
        lo, hi = kernel.sqrt_interval(Q(7, 3), 48)
        self.assertLessEqual(lo*lo, Q(7, 3)); self.assertGreaterEqual(hi*hi, Q(7, 3)); self.assertLessEqual(hi-lo, Q(1, 2**48))

    def test_square_root_negative_refused(self):
        with self.assertRaises(ValueError):
            kernel.sqrt_interval(Q(-1), 48)

    def test_distinct_decay_bounds(self):
        for x in (Q(0), Q(1, 10), Q(1), Q(6)):
            a, b = kernel.decay(x), audit.exponential(x)
            self.assertLessEqual(a[0], b[1]); self.assertLessEqual(b[0], a[1])

    def test_decay_support(self):
        for x in (Q(-1), Q(7)):
            with self.assertRaises(ValueError):
                kernel.decay(x)

    def test_outward_integer_storage(self):
        value = [Q(-1, 3), Q(2, 7)]; stored = kernel.integers(value, 24); read = kernel.rational(stored, 24)
        self.assertLessEqual(read[0], value[0]); self.assertGreaterEqual(read[1], value[1])

    def test_fixed_row_and_independent_audit(self):
        row = kernel.case(self.profile, Q(1), self.inputs, self.protocol)
        self.assertEqual(len(row), 18); self.assertEqual(row[4], 'PASS')
        checks = audit.check_case(row, self.profile, Q(1), self.inputs, self.protocol)
        self.assertEqual(checks['active_holds'], 3); self.assertEqual(checks['summary_pairs'], 6)

    def test_zero_duration_overload_is_ignored(self):
        p = deepcopy(self.profile); p['segments'].insert(0, ['zero_duration', 1000., 0., False])
        self.assertEqual(kernel.case(p, Q(1), self.inputs, self.protocol), kernel.case(self.profile, Q(1), self.inputs, self.protocol))

    def test_first_active_fold_has_unavailable_diagnostics(self):
        p = deepcopy(self.profile); p['segments'].insert(1, ['fold', 50., 1., False])
        row = kernel.case(p, Q(1), self.inputs, self.protocol)
        self.assertEqual(row[:6], ['NO_STABLE_BRANCH', 'UNAVAILABLE', 'UNAVAILABLE', 'UNAVAILABLE', 'FAIL', 1])
        self.assertEqual(row[6:], [None]*12)

    def test_chemical_failure_keeps_only_requested_diagnostics(self):
        p = dict(self.profile, available_Wh=.01)
        row = kernel.case(p, Q(1), self.inputs, self.protocol)
        self.assertEqual(row[2], 'FAIL'); self.assertEqual(row[4], 'FAIL'); self.assertIsNotNone(row[10])

    def test_voltage_cutoff_can_fail_before_fold(self):
        row = kernel.case(self.profile, Q(1), dict(self.inputs, minimum_terminal_V='9'), self.protocol)
        self.assertEqual(row[0], 'PASS'); self.assertEqual(row[1], 'FAIL'); self.assertEqual(row[4], 'FAIL')

    def test_lossless_energy_matches_terminal_work(self):
        row = kernel.case(self.profile, Q(0), self.inputs, self.protocol)
        expected = sum(Q(s[1])*Q(s[2])/3600 for s in self.profile['segments'])
        lo, hi = kernel.rational(row[8:10], self.protocol['energy_Wh_bits'])
        self.assertLessEqual(lo, expected); self.assertGreaterEqual(hi, expected)
        self.assertEqual(row[10:18], [300*2**24]*8)

    def test_mass_scaling_preserves_voltage_and_temperature(self):
        p = dict(self.profile, mass_kg=4., available_Wh=2., segments=[[n, power*2, seconds, reserve] for n, power, seconds, reserve in self.profile['segments']])
        a = kernel.case(self.profile, Q(1), self.inputs, self.protocol); b = kernel.case(p, Q(1), self.inputs, self.protocol)
        self.assertEqual(a[6:8], b[6:8]); self.assertEqual(a[10:], b[10:])

    def test_adjacent_exchange_identity(self):
        start, qa, qb, Ea, Eb = Q(7), Q(2), Q(5), Q(1, 2), Q(1, 3)
        ab = Eb*(Ea*start+(1-Ea)*qa)+(1-Eb)*qb
        ba = Ea*(Eb*start+(1-Eb)*qb)+(1-Ea)*qa
        self.assertEqual(ab-ba, (qb-qa)*(1-Ea)*(1-Eb))

    def test_all_fixture_permutation_peaks_bounded_by_ascending_final(self):
        holds = []
        for _, power, seconds, _ in self.profile['segments']:
            holds.append(dict(kernel.hold(Q(power)/2, Q(1), Q(10), self.protocol), duration_s=Q(seconds), power_per_kg=Q(power)/2))
        order = sorted(range(3), key=lambda i: holds[i]['power_per_kg'])
        _, high = kernel.temperature_history(holds, order, Q(300), Q(100), Q(1), self.protocol)
        _, low = kernel.temperature_history(holds, list(reversed(order)), Q(300), Q(100), Q(1), self.protocol)
        for perm in permutations(range(3)):
            peak, final = kernel.temperature_history(holds, perm, Q(300), Q(100), Q(1), self.protocol)
            self.assertLessEqual(peak[0], high[1]); self.assertLessEqual(low[0], final[1]); self.assertLessEqual(final[0], high[1])

    def test_no_active_holds_refused(self):
        p = dict(self.profile, segments=[['none', 10., 0., False]])
        with self.assertRaises(ValueError):
            kernel.case(p, Q(1), self.inputs, self.protocol)

    def test_zero_conductance_outside_model(self):
        with self.assertRaises(ValueError):
            kernel.case(self.profile, Q(1), dict(self.inputs, ambient_conductance_W_kgK='0'), self.protocol)

    def test_shifted_temperature_report_refused(self):
        row = kernel.case(self.profile, Q(1), self.inputs, self.protocol); row[16] += 2**24; row[17] += 2**24
        with self.assertRaises(ValueError):
            audit.check_case(row, self.profile, Q(1), self.inputs, self.protocol)

    def test_gate_promotion_refused(self):
        row = kernel.case(self.profile, Q(1), self.inputs, self.protocol); row[4] = 'FAIL'
        with self.assertRaises(ValueError):
            audit.check_case(row, self.profile, Q(1), self.inputs, self.protocol)

    def test_exact_records_exclusive_and_strict(self):
        with tempfile.TemporaryDirectory(prefix='ae02-pack-control-') as temporary:
            path = Path(temporary)/'one.json'; value = {'q': Q(1, 3)}
            common.write(path, value); self.assertEqual(common.load(path), value)
            with self.assertRaises(FileExistsError):
                common.write(path, value)
            other = Path(temporary)/'bad.json'
            for raw in ('{"a":1,"a":2}', '{"a":NaN}'):
                other.write_text(raw)
                with self.assertRaises(ValueError):
                    common.load(other)


if __name__ == '__main__':
    unittest.main()
