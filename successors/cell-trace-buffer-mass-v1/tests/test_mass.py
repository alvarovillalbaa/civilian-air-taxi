from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_mass import allocation
from run_mass import budget, classify, fits


RATING = {"usable_Wh_per_kg": 20, "output_W_per_kg": 1000}


def node(energy, power, prefix=0):
    return {"drawdown_J": [energy, energy], "discharge_W": [power, power],
            "empty_prefix_deficit_J": [prefix, prefix]}


class MassTests(unittest.TestCase):
    def test_added_mass_increases_budget_without_removing_demand(self):
        self.assertEqual(budget(Q(1000), 100, RATING), (720000, 10000))
        self.assertTrue(fits(node(720000, 10000), budget(Q(1000), 100, RATING)))
        self.assertFalse(fits(node(720000, 10000, prefix=1), budget(Q(1000), 100, RATING)))

    def test_right_budget_can_exclude_whole_interval(self):
        cases = [node(1440001, 0), node(1440001, 0), node(1440001, 0)]
        expected = {"status": "excluded", "minimum_allocation_bp": None, "possible_intervals_bp": []}
        self.assertEqual(classify([0, 100, 200], cases, Q(1000), RATING), expected)
        self.assertEqual(allocation([0, 100, 200], cases, Q(1000), RATING), expected)

    def test_grid_witness_and_bounds_keep_possible_earlier_allocations(self):
        cases = [node(700000, 10001), node(710000, 10002), node(715000, 15000)]
        expected = {"status": "feasible", "minimum_allocation_bp": [100, 200], "possible_intervals_bp": [[100, 200]]}
        self.assertEqual(classify([0, 100, 200], cases, Q(1000), RATING), expected)
        self.assertEqual(allocation([0, 100, 200], cases, Q(1000), RATING), expected)

    def test_grid_failures_can_leave_continuous_feasible_region_unresolved(self):
        cases = [node(700000, 10001), node(710000, 10002), node(715000, 15000, prefix=1)]
        expected = {"status": "indeterminate", "minimum_allocation_bp": None, "possible_intervals_bp": [[100, 200]]}
        self.assertEqual(classify([0, 100, 200], cases, Q(1000), RATING), expected)
        self.assertEqual(allocation([0, 100, 200], cases, Q(1000), RATING), expected)


if __name__ == "__main__":
    unittest.main()
