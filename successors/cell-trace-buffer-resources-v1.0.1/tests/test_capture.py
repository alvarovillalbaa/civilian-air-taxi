from fractions import Fraction as Q
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_corrected import evaluate_panel
from run_resources import US


class CaptureTests(unittest.TestCase):
    def test_returns_distinct_complete_targets_and_arms(self):
        plan = {"recovered_gain_percent": [50, 90],
                "arms": {"ideal": [20, 20, None], "losses": [19, 19, None], "losses_limited_charge": [19, 19, 10]}}
        old = {"power_bp": [2000, 2000], "buffer_bp": [8000, 8000]}
        source = [(0, US, US, 300, 300, 300, 300), (1, US, US, 20, 20, 20, 20)]
        result = evaluate_panel(plan, old, (Q(100), Q(100)), [source])
        self.assertEqual(result["status"], "eligible")
        half, edge = (result["targets"][t] for t in ("50", "90"))
        self.assertEqual((half["load_bp"], edge["load_bp"]), (5000, 7400))
        self.assertEqual(half["arms"]["ideal"]["capacity_J"], [30, 30])
        self.assertEqual(edge["arms"]["losses_limited_charge"]["status"], "prefix_failure")


if __name__ == "__main__":
    unittest.main()
