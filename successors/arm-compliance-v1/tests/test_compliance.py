from fractions import Fraction as Q
import unittest

from compliance import battery_interval, extra_shear, limits, thresholds


class ComplianceTests(unittest.TestCase):
    def test_dyadic_gross_and_actual_circular_area_ratio(self):
        self.assertEqual(battery_interval((12, 16), 4, Q(5)), (4, 11))
        shear = extra_shear(Q("0.24"), Q("0.01"), Q(5), Q("0.1"))
        self.assertEqual(shear, Q(795, 100000))
        self.assertEqual(extra_shear(Q("0.24"), Q("0.01"), Q(5), None), 0)

    def test_classifications_and_the_two_boundary_equalities(self):
        flex, dry, inner, outer = Q(22), Q(2), (Q(3), Q(6)), (Q(2), Q(8))
        for cap, label in ((10, "PRESERVED"), (8, "PRESERVED"), (7, "NONEMPTY_EFFECT_UNRESOLVED"),
                           (6, "NONEMPTY_EFFECT_UNRESOLVED"), (4, "TRUNCATED"), (3, "TRUNCATED"),
                           (2, "EXISTENCE_UNRESOLVED"), (1, "EXCLUDED")):
            with self.subTest(cap=cap):
                r = limits(flex, dry, inner, outer, flex / (dry + cap) - 1)
                self.assertEqual((r["status"], r["battery_cap_kg"]), (label, cap))
                self.assertEqual(r["inner_kg"], None if cap < 3 else (3, min(6, cap)))
                self.assertEqual(r["outer_kg"], None if cap < 2 else (2, min(8, cap)))

    def test_preserve_native_boundary_and_use_inner_outer_thresholds(self):
        inner, outer = (Q(5), Q(7)), (Q(4), Q(9))
        r = limits(Q(17), Q(9), inner, outer, Q(0))
        self.assertEqual((r["status"], r["inner_kg"], r["outer_kg"]), ("BASELINE", inner, outer))
        self.assertEqual(thresholds(Q(17), Q(9), inner, outer),
                         {"preserve_all": (Q(0), Q(1, 16)), "retain_some": (Q(3, 14), Q(4, 13))})
