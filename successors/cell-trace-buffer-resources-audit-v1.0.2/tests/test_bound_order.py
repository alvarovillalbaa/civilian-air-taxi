from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_checked import shortfall_bounds


class BoundOrderTests(unittest.TestCase):
    def test_larger_guaranteed_flow_reduces_requirement(self):
        self.assertEqual(shortfall_bounds([(1, 5), (-10, -6)]), ((1, 6), (9, 10)))


if __name__ == "__main__":
    unittest.main()
