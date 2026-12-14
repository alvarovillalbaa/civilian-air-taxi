from fractions import Fraction as Q
import unittest

from audit import excluded, record
from run import alternatives
from screen import Waveform, bracket, phase_support, root_ticks, specific_caps


class TraceScreenTests(unittest.TestCase):
    def test_first_touch_closes_even_when_voltage_recovers(self):
        tape = [tuple(map(Q, row)) for row in [(4, 4, 3), (6, 2, 3), (8, 4, 3)]]
        wave = Waveform(tape, Q(1), Q(0), Q(3))
        self.assertEqual(wave.limit, 1)
        self.assertEqual(specific_caps(wave, Q(1), [[(Q(0), Q(1))]]), (9,))
        self.assertIsNone(specific_caps(wave, Q(2), [[(Q(0), Q(2))]]))
        stop, scan = record(tape, Q(1), Q(3), Q(0))
        self.assertEqual((stop, scan(Q(0), Q(1))), (1, 9))

    def test_phase_power_uses_interpolated_product_and_all_knots(self):
        tape = [tuple(map(Q, row)) for row in [(0, 4, 2), (2, 2, 4), (4, 3, 4)]]
        wave = Waveform(tape, Q(1), Q(0), Q(1))
        self.assertEqual(wave.power(Q(1)), 9)
        self.assertEqual(wave.interval_minimum(Q(1), Q(3)), 8)

    def test_clock_placements_and_edge_union(self):
        durations = tuple(map(Q, (1, 2, 4)))
        self.assertEqual(phase_support(durations, False), [[(0, 1)], [(1, 3)], [(3, 7)]])
        self.assertEqual(phase_support(durations, True)[0], [[0, 1], [2, 3], [4, 5], [6, 7]])
        self.assertEqual(phase_support(durations, True)[2], [[0, 7]])

    def test_no_mixed_rate_for_all_cell_comparator(self):
        caps = {("X", 1, 5, 1): [(4, 2), (5, 3)], ("X", 2, 5, 1): [None, (6, 4)],
                ("X", 1, 5, 3): [(2, 4), (3, 5)], ("X", 2, 5, 3): [(5, 3), (6, 7)]}
        common, best = alternatives(caps, {"cells": [1, 2], "label_rates_c": [1, 3]}, "X", 5, Q(1, 2))
        self.assertEqual(common, {(3,): (1, Q(3, 2))})
        self.assertEqual(len(best), 4)

    def test_exact_mass_bracket_at_boundary(self):
        self.assertEqual(root_ticks(Q(5), 100), (223, 224))
        curves, caps = [(Q(0), Q(2), Q(0))], [Q(1)]
        self.assertEqual(bracket(Q(1), curves, caps, (200, 300), (200, 300), 100, 10000),
                         (4444, 4445, 300))
        self.assertTrue(excluded(Q(4445, 10000), Q(1), curves, caps, Q(2), Q(3)))
        self.assertFalse(excluded(Q(4444, 10000), Q(1), curves, caps, Q(2), Q(3)))


if __name__ == "__main__":
    unittest.main()
