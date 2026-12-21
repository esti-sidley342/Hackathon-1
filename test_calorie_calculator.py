"""
Tests for calorie_calculator.py.  Run with:  python -m unittest -v
"""

import unittest

from calorie_calculator import (
    calculate_bmr, calculate_goal_target, estimate_maintenance,
    goal_allowed, meal_limits, safety_limits,
)


class TestBMR(unittest.TestCase):
    def test_male(self):
        # 10*80 + 6.25*180 - 5*30 + 5 = 1780
        self.assertEqual(calculate_bmr("male", 80, 180, 30), 1780)

    def test_female(self):
        # 10*65 + 6.25*165 - 5*30 - 161 = 1370.25
        self.assertAlmostEqual(calculate_bmr("female", 65, 165, 30), 1370.25)

    def test_bad_gender(self):
        with self.assertRaises(ValueError):
            calculate_bmr("other", 70, 170, 30)


class TestMaintenance(unittest.TestCase):
    def test_moderately_active_male(self):
        result = estimate_maintenance("male", 80, 180, 30, 1.55)
        self.assertEqual(result["bmr"], 1780)
        self.assertEqual(result["maintenance"], 2760)
        self.assertEqual(result["bmi"], 24.7)


class TestSafetyLimits(unittest.TestCase):
    def test_male_limits(self):
        # min = max(1500, 75% of 2760 = 2070); max = 2760 + min(500, 552)
        self.assertEqual(safety_limits("male", 2760), (2070, 3260))

    def test_female_absolute_minimum(self):
        # 75% of 1640 = 1230, above the 1200 floor
        self.assertEqual(safety_limits("female", 1640), (1230, 1970))

    def test_small_maintenance_never_forces_surplus(self):
        # Maintenance below the 1200 floor: minimum becomes maintenance itself
        low, high = safety_limits("female", 1150)
        self.assertEqual(low, 1150)
        self.assertEqual(high, 1150 + 230)


class TestGoalTargets(unittest.TestCase):
    def test_maintain(self):
        r = calculate_goal_target("male", 2760, 24.7, "maintain", 0)
        self.assertEqual(r["target"], 2760)
        self.assertEqual(r["notes"], [])

    def test_steady_loss(self):
        r = calculate_goal_target("male", 2760, 24.7, "lose", -500)
        self.assertEqual(r["target"], 2260)
        self.assertEqual(r["weekly_change_kg"], -0.45)

    def test_fast_loss_is_raised_to_safe_minimum(self):
        # 1640 - 750 = 890, below the safe minimum of 1230
        r = calculate_goal_target("female", 1640, 23.9, "lose", -750)
        self.assertEqual(r["target"], 1230)
        self.assertTrue(any("safe minimum" in n for n in r["notes"]))

    def test_bulk_is_capped_at_safe_maximum(self):
        # 1640 + 500 = 2140, above the safe maximum of 1970 (20% surplus)
        r = calculate_goal_target("female", 1640, 23.9, "bulk", 500)
        self.assertEqual(r["target"], 1970)
        self.assertTrue(any("safe maximum" in n for n in r["notes"]))

    def test_lean_bulk(self):
        r = calculate_goal_target("male", 2760, 24.7, "bulk", 250)
        self.assertEqual(r["target"], 3010)
        self.assertGreater(r["weekly_change_kg"], 0)

    def test_underweight_cannot_lose(self):
        allowed, _ = goal_allowed("lose", 17.5)
        self.assertFalse(allowed)
        with self.assertRaises(ValueError):
            calculate_goal_target("female", 1600, 17.5, "lose", -250)

    def test_underweight_can_bulk(self):
        r = calculate_goal_target("female", 1600, 17.5, "bulk", 250)
        self.assertEqual(r["target"], 1850)

    def test_obese_bulk_gets_warning(self):
        r = calculate_goal_target("male", 3000, 32.0, "bulk", 250)
        self.assertTrue(any("BMI" in n for n in r["notes"]))


class TestMealLimits(unittest.TestCase):
    def test_split(self):
        self.assertEqual(meal_limits(2000),
                         {"breakfast": 500, "lunch": 700, "dinner": 600, "snack": 200})


if __name__ == "__main__":
    unittest.main()
