from fractions import Fraction as Q
import sys
from pathlib import Path
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from run_energy_buffer import Source, certificate, integral, parent


class EnergyBufferTests(unittest.TestCase):
    def test_integral_includes_quadratic_product(self):
        self.assertEqual(integral(Q(6), Q(3), Q(4), Q(1), Q(3)), 43)
        wave = parent.rates.Waveform([(Q(10), Q(3), Q(1)), (Q(16), Q(4), Q(3))], Q(1), Q(0), Q(2))
        source = Source(wave, Q(6))
        self.assertEqual(source.work(Q(3)), Q(59, 4))
        self.assertEqual(source.work(Q(6)), 43)

    def test_reordering_load_changes_the_value_of_early_surplus(self):
        wave = parent.rates.Waveform([(Q(0), Q(4), Q(1, 4)), (Q(4), Q(4), Q(1, 4))], Q(1), Q(0), Q(3))
        source = Source(wave, Q(4))
        p = (Q(1, 2), Q(3, 2))
        def order(first, last):
            return ((first, ((Q(0), Q(1)),)), (last, ((Q(1), Q(2)),)))

        self.assertEqual(certificate(source, 2, Q(1), p, order(0, 1)), (Q(2, 3), Q(1), Q(1), Q(1)))
        self.assertEqual(certificate(source, 2, Q(1), p, order(1, 0)), (Q(2, 3), Q(2, 3), Q(2, 3), Q(1)))


if __name__ == "__main__":
    unittest.main()
