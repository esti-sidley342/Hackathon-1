"""Tests for height and weight unit conversions (units.py)."""

import unittest

from units import (cm_to_ft_in, format_change, format_height, format_weight, ft_in_to_cm, kg_to_st_lb,
                   st_lb_to_kg)


class UnitsTest(unittest.TestCase):
    def test_height(self):
        self.assertEqual(cm_to_ft_in(165), (5, 5.0))
        self.assertEqual(cm_to_ft_in(182.9), (6, 0.0))
        self.assertEqual(ft_in_to_cm(5, 5), 165.1)
        self.assertEqual(ft_in_to_cm(6), 182.9)
        for cm in (120, 150.5, 170, 199, 230):            # round trip within a millimetre or so
            self.assertAlmostEqual(ft_in_to_cm(*cm_to_ft_in(cm)), cm, delta=0.2)

    def test_weight(self):
        self.assertEqual(kg_to_st_lb(72), (11, 4.7))
        self.assertEqual(kg_to_st_lb(63.5), (10, 0.0))
        self.assertEqual(st_lb_to_kg(11, 4.7), 72.0)
        self.assertEqual(st_lb_to_kg(10), 63.5)
        for kg in (30, 55.2, 72, 101.6, 300):
            self.assertAlmostEqual(st_lb_to_kg(*kg_to_st_lb(kg)), kg, delta=0.1)

    def test_negative_values_refused(self):
        with self.assertRaises(ValueError):
            ft_in_to_cm(-1, 0)
        with self.assertRaises(ValueError):
            st_lb_to_kg(10, -2)

    def test_formatting(self):
        self.assertEqual(format_height(165), "165 cm")
        self.assertEqual(format_height(165, "ft"), "5 ft 5 in")
        self.assertEqual(format_weight(72), "72 kg")
        self.assertEqual(format_weight(72, "st"), "11 st 4.7 lb")
        self.assertEqual(format_change(-1.4), "-1.4 kg")
        self.assertEqual(format_change(-1.4, "st"), "-3.1 lb")


if __name__ == "__main__":
    unittest.main()
