from fractions import Fraction as Q
from itertools import pairwise
from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_predischarge import explicit_domains
from run_predischarge import expand, rates


class EarlierDischargeTests(unittest.TestCase):
    def test_gaps_close_only_at_touch(self):
        domains = [[(Q(0), Q(2)), (Q(4), Q(6)), (Q(9), Q(11))]]
        self.assertEqual(expand(domains, 1), [[[0, 3], [4, 7], [9, 12]]])
        self.assertEqual(expand(domains, 2), [[[0, 8], [9, 13]]])
        self.assertEqual(expand(domains, 3), [[[0, 14]]])
        self.assertEqual(domains[0][0], (0, 2))

    def test_exact_projection_against_explicit_orders(self):
        for durations in ((Q(2), Q(3), Q(17), Q(7)), (Q(2, 3), Q(7, 4), Q(7, 4))):
            for clock in ("listed", "every_order"):
                domains = rates.phase_support(durations, clock == "every_order")
                for budget in (0, Q(1, 3), 2, 5):
                    predicted = [list(map(tuple, intervals)) for intervals in expand(domains, budget)]
                    self.assertEqual(predicted, list(explicit_domains(durations, clock, budget)))

    def test_horizon_and_translated_interval_minima(self):
        wave = rates.Waveform([(Q(0), Q(5), Q(2)), (Q(2), Q(4), Q(2)), (Q(5), Q(2), Q(2))],
                              Q(1), Q(0), Q(3))
        domains = rates.phase_support((Q(1), Q(1)), False)
        observed = []
        for earlier in (0, Q(1, 2), 1, Q(3, 2), 2):
            observed.append(rates.specific_caps(wave, 2 + earlier, expand(domains, earlier)))
        self.assertTrue(all(all(a >= b for a, b in zip(previous, following, strict=True))
                            for previous, following in pairwise(observed[:-1])))
        self.assertEqual(observed[-2][-1], 6)
        self.assertIsNone(observed[-1])
