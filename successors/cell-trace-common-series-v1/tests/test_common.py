from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from audit_common import installed_options
from run_common import parallel_span, solve


class CommonSeriesTests(unittest.TestCase):
    def test_open_string_keeps_mass_but_loses_all_its_power(self):
        args = (Q(100),Q(1),Q(20),[Q(1010)],[Q(10)],10000,5000)
        self.assertEqual(parallel_span(2,0,*args),[47,49])
        self.assertEqual(parallel_span(2,1,*args),[47,48])
        self.assertEqual(installed_options(2,1,*args),[47,48])

    def test_same_topology_can_pass_nominal_and_fail_one_open(self):
        args = (Q(100),Q(1),Q(20),[Q(1040)],[Q(10)],10000,5000)
        self.assertEqual(parallel_span(4,0,*args),[24,24])
        self.assertIsNone(parallel_span(4,1,*args))
        self.assertEqual(installed_options(4,1,*args),[])

    def test_held_installation_mass_controls_buffer_with_one_open(self):
        rows = solve(2,1,Q(100),Q(1),{"usable_Wh_per_kg":1},[48,48],96,
                     lambda n:[0,0,7200,7200] if n == 94 else self.fail(n))
        self.assertEqual(rows["witness"],{"parallel":48,"buffer_kg":Q(4)})
        self.assertEqual(rows["winner_cells"],94)


if __name__ == "__main__":
    unittest.main()
