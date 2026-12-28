from fractions import Fraction as Q
import unittest

from audit_rates import first_at_surface
from thermal import surface_limit


class ThermalDataTests(unittest.TestCase):
    def test_contact_interpolates_relative_to_unbiased_opening(self):
        data = [tuple(map(Q, row)) for row in [(2,4,3,20),(6,3,3,25)]]
        self.assertEqual(surface_limit(data, Q(5), Q(1,2)), Q(40,11))
        self.assertEqual(first_at_surface(data, Q(5), Q(1,2)), Q(40,11))

    def test_first_touch_limits_even_after_cooling(self):
        data = [tuple(map(Q, row)) for row in [(2,4,3,20),(6,3,3,25),(9,3,3,21)]]
        self.assertEqual(surface_limit(data, Q(5), Q(0)), Q(4))
        self.assertEqual(first_at_surface(data,Q(5),Q(0)), Q(4))
        self.assertEqual(surface_limit(data, Q(5), Q(-1,2)), Q(7))

    def test_record_end_is_the_limit_without_contact(self):
        data = [tuple(map(Q, row)) for row in [(2,4,3,20),(10,3,3,21)]]
        self.assertEqual(surface_limit(data, Q(5), Q(1,2)), Q(8))
        self.assertEqual(first_at_surface(data, Q(5), Q(1,2)), Q(8))


if __name__ == "__main__":
    unittest.main()
