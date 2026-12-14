from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_topology import choices, replay_account
from run_topology import buffer_mass, output_span, series_span, stock_search, topologies


class TopologyTests(unittest.TestCase):
    def test_common_series_count_between_voltage_limits(self):
        self.assertIsNone(series_span([600, 800], Q(3), Q(21, 5)))
        self.assertEqual(series_span([600, 850], Q(3), Q(21, 5)), [200, 202])

    def test_output_requires_cell_supply_and_used_buffer_mass(self):
        self.assertEqual(output_span(Q(100),Q(1),Q(20),[Q(1040)],[Q(10)],10000,5000), [94,96])
        self.assertEqual(buffer_mass(Q(100),Q(1),96), 4)

    def test_integer_products_drop_dominated_lower_parallel_counts(self):
        pack = Q(100)
        self.assertEqual(topologies([7,8],[88,100],pack,Q(1)),{91:(7,13),98:(7,14),88:(8,11),96:(8,12)})
        self.assertEqual(choices([7,8],[88,100],pack,Q(1)),{88,91,96,98})

    def test_integer_stock_exclusion_accounts_for_every_cell_count(self):
        counts = [100,108,110]
        samples = {100:[1,1,20,20],108:[1,1,30,30],110:[0,0,30,30]}
        capacity = lambda n: 129-n
        result = stock_search(counts,capacity,Q(108),samples.__getitem__)
        self.assertEqual(result["status"],"stock_excluded")
        replay_account(result | {"witness":None},counts,samples,capacity)


if __name__ == "__main__":
    unittest.main()
