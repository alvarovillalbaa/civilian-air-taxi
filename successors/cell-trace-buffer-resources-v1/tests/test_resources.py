from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from audit_resources import displacement
from run_resources import US, energy_ticks, extremes, flow_bounds


def source_cell(index, watts, dt=1):
    delay = dt*US
    return (index, delay, delay, watts, watts, watts*dt, watts*dt)


class ResourceTests(unittest.TestCase):
    def test_later_surplus_cannot_repair_an_empty_prefix(self):
        demand = [(100, 100), (100, 100)]
        surplus, deficit = source_cell(0, 200), source_cell(1, 0)
        self.assertEqual(extremes([surplus, deficit], demand, None, 20, 20), (0, 0, 100, 100))
        self.assertEqual(extremes([deficit, surplus], demand, None, 20, 20), (100, 100, 100, 100))

    def test_drawdown_is_not_just_terminal_stock_or_total_deficit(self):
        power = [source_cell(i, w) for i, w in enumerate([200, 20, 150, 10])]
        self.assertEqual(extremes(power, [(100, 100)]*4, None, 20, 20), (20, 20, 120, 120))
        self.assertEqual(displacement([100, -80, 50, -90]), (20, 120))

    def test_charge_limit_and_both_losses(self):
        power = [source_cell(0, 300), source_cell(1, 81)]
        self.assertEqual(extremes(power, [(100, 100)]*2, 40, 19, 19), (0, 0, 20, 20))
        self.assertEqual(extremes(power, [(100, 100)]*2, 20, 19, 19), (1, 1, 20, 20))

    def test_outward_rounding_and_crossing_flow(self):
        self.assertEqual(energy_ticks(-3, 499999, 500000, False), -2)
        self.assertEqual(energy_ticks(-3, 499999, 500000, True), -1)
        slot = (0, US, US, 50, 150, 100, 100)
        self.assertEqual(flow_bounds(slot, [(100, 100)], 20, 20, 20), (-50, 20))


if __name__ == "__main__":
    unittest.main()
