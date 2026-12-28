from fractions import Fraction as Q
import unittest

from audit_partial_order import enumerate_orders, explicit_domains
from run_partial_order import ARMS, NOMINAL, RESERVES, support, union


class PartialOrderTests(unittest.TestCase):
    def test_reachable_prefixes_and_order_counts(self):
        for names, expected in ((NOMINAL + RESERVES, (48, 24, 4)),
                                (NOMINAL[:-1] + RESERVES, (12, 6, 2))):
            durations = tuple(map(Q, range(1, len(names) + 1)))
            for rule, count in zip(ARMS, expected, strict=True):
                checked_count, starts = support(names, durations, rule)
                self.assertEqual(checked_count, count)
                self.assertEqual((checked_count, starts), enumerate_orders(names, durations, rule))

    def test_earlier_discharge_merges_allowed_placements(self):
        durations = (Q(2),)
        starts = ((Q(0), Q(3), Q(10)),)
        independent = explicit_domains(durations, starts, Q(2))[0]
        self.assertEqual(union((x, x + 4) for x in starts[0]), [list(pair) for pair in independent])
        self.assertEqual(independent, [(0, 7), (10, 14)])
