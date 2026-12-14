from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_allocation import covered, decisions
from run_allocation import clipped_intervals, ideal_limit, power_interval, search


def node(deficit, drawdown):
    return {"empty_prefix_deficit_J": [deficit, deficit], "drawdown_J": [drawdown, drawdown], "discharge_W": [0, 0]}


class AllocationTests(unittest.TestCase):
    def test_power_constraint_may_supply_a_lower_or_upper_threshold(self):
        self.assertEqual(power_interval([Q(101)], [Q(100)], Q(300)), [Q(50), Q(500)])
        self.assertEqual(power_interval([Q(99)], [Q(100)], Q(50)), [Q(0), Q(200)])
        self.assertIsNone(power_interval([Q(101)], [Q(100)], Q(100)))

    def test_capped_ideal_result_provides_no_lossless_tightening(self):
        self.assertEqual(ideal_limit(9900, 10000), 500)
        self.assertEqual(ideal_limit(8955, 9000), 50)
        self.assertEqual(clipped_intervals([[0, 100]], [Q(49), Q(70)], Q(50)), [(Q(49), Q(50))])

    def test_hidden_witness_and_excluded_later_masses(self):
        def probe(x):
            return node(int(x >= 80), 40)

        calls = {}
        def recorded(x):
            calls[x] = probe(x)
            return calls[x]

        domain = [(Q(0), Q(100))]
        result = search(domain, Q(1), recorded, Q(1))
        self.assertEqual(result["status"], "feasible")
        lo, hi = result["minimum_allocation_bp"]
        self.assertTrue(lo <= 40 <= hi and hi-lo <= 1)
        decisions(result, domain, calls, 1, 1)

    def test_joint_gates_exclude_an_entire_interval(self):
        domain = [(Q(0), Q(100))]
        result = search(domain, Q(1), lambda x: node(int(x >= 50), 80), Q(1))
        self.assertEqual(result["status"], "excluded")
        self.assertTrue(covered(domain[0], [r[:2] for r in result["rejected"]]))
        self.assertFalse(covered(domain[0], [(0, 49), (50, 100)]))


if __name__ == "__main__":
    unittest.main()
