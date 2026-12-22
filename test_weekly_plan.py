"""
Tests for weekly_plan.py and shopping_list.py.  Run with:  python -m unittest -v
"""

import random
import unittest

from preferences import FoodPreferences
from shopping_list import ShoppingList, normalise, section_for
from weekly_plan import DAYS, EveryDayDifferent, SomeRepeats, WeeklyPlanner


def make_pool(meal_type, n, calories, ingredients):
    return [{"name": f"{meal_type} {i}", "type": meal_type, "calories": calories + i * 5,
             "protein": 20, "tags": [], "ingredients": ingredients} for i in range(n)]


POOLS = {
    "breakfast": make_pool("breakfast", 10, 300, ["eggs", "bread", "salt and pepper"]),
    "lunch": make_pool("lunch", 10, 450, ["chicken breasts", "garlic cloves", "rice"]),
    "dinner": make_pool("dinner", 10, 550, ["salmon fillets", "garlic", "lemon, juice of"]),
    "snack": make_pool("snack", 10, 120, ["apple", "peanut butter"]),
}


class TestSchedules(unittest.TestCase):
    def test_every_day_different(self):
        self.assertEqual(EveryDayDifferent().days_for_meal("dinner"), [0, 1, 2, 3, 4, 5, 6])

    def test_some_repeats_blocks(self):
        schedule = SomeRepeats({"breakfast": 1, "lunch": 3, "dinner": 4})
        self.assertEqual(schedule.days_for_meal("breakfast"), [0] * 7)
        self.assertEqual(schedule.days_for_meal("lunch"), [0, 0, 0, 1, 1, 2, 2])
        self.assertEqual(schedule.days_for_meal("dinner"), [0, 0, 1, 1, 2, 2, 3])

    def test_invalid_counts(self):
        with self.assertRaises(ValueError):
            SomeRepeats({"dinner": 8})
        with self.assertRaises(ValueError):
            SomeRepeats({"brunch": 2})

    def test_polymorphism(self):
        # The planner can use any schedule through the same methods
        for schedule in [EveryDayDifferent(), SomeRepeats()]:
            self.assertEqual(len(schedule.days_for_meal("lunch")), 7)
            self.assertIsInstance(schedule.describe(), str)


class TestWeeklyPlanner(unittest.TestCase):
    def setUp(self):
        random.seed(1)

    def test_every_day_different_has_no_repeats(self):
        plan = WeeklyPlanner(POOLS, 1800, EveryDayDifferent()).build()
        self.assertEqual(len(plan.days), 7)
        for t in ["breakfast", "lunch", "dinner"]:
            names = [day[t]["name"] for day in plan.days]
            self.assertEqual(len(set(names)), 7, t)

    def test_some_repeats(self):
        plan = WeeklyPlanner(POOLS, 1800, SomeRepeats({"breakfast": 1, "lunch": 2, "dinner": 3})).build()
        self.assertEqual(len({day["breakfast"]["name"] for day in plan.days}), 1)
        self.assertEqual(len({day["dinner"]["name"] for day in plan.days}), 3)
        self.assertTrue(plan.is_leftover(1, "breakfast"))

    def test_every_day_under_target(self):
        plan = WeeklyPlanner(POOLS, 1800, EveryDayDifferent()).build()
        for i in range(7):
            self.assertLessEqual(plan.day_total(i), 1800)
        self.assertGreater(plan.average(), 1500)       # snacks fill the gap

    def test_target_too_low(self):
        with self.assertRaises(ValueError):
            WeeklyPlanner(POOLS, 900, EveryDayDifferent(), attempts=20).build()

    def test_favourites_picked_more(self):
        prefs = FoodPreferences(favourite_words=["dinner 3"])
        counts = 0
        for seed in range(30):
            random.seed(seed)
            plan = WeeklyPlanner(POOLS, 1800, SomeRepeats({"dinner": 1}), prefs, attempts=5).build()
            counts += plan.days[0]["dinner"]["name"] == "dinner 3"
        self.assertGreater(counts, 6)    # ~1 in 10 without the boost


class TestShoppingList(unittest.TestCase):
    def test_normalise(self):
        self.assertEqual(normalise("Garlic Cloves"), ["garlic"])
        self.assertEqual(normalise("salt and pepper"), ["salt", "black pepper"])
        self.assertEqual(normalise("water"), [])
        self.assertEqual(normalise("ground cumin"), ["cumin"])
        self.assertEqual(normalise("ground beef"), ["ground beef"])

    def test_sections(self):
        self.assertEqual(section_for("chicken broth"), "Pantry, sauces & tins")
        self.assertEqual(section_for("chicken breasts"), "Meat & fish")
        self.assertEqual(section_for("red bell pepper"), "Fruit & vegetables")
        self.assertEqual(section_for("red pepper flakes"), "Herbs & spices")
        self.assertEqual(section_for("salt"), "Basics - check you have")

    def test_list_merges_and_counts(self):
        random.seed(2)
        plan = WeeklyPlanner(POOLS, 1800, SomeRepeats({"breakfast": 1, "lunch": 7, "dinner": 7})).build()
        items = {i["name"]: i for i in ShoppingList(plan).items}
        # "garlic cloves" (lunches) and "garlic" (dinners) are one item
        self.assertIn("garlic", items)
        self.assertNotIn("garlic cloves", items)
        self.assertEqual(len(items["garlic"]["recipes"]), 14)
        # one breakfast recipe eaten 7 times
        self.assertEqual(len(items["bread"]["recipes"]), 1)
        self.assertEqual(items["bread"]["meals"], 7)
        self.assertNotIn("water", items)


if __name__ == "__main__":
    unittest.main()
