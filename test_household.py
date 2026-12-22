"""
Tests for household size: servings to cook and shopping-list servings.
Run with:  python -m unittest -v
"""

import random
import unittest

from shopping_list import ShoppingList
from summary import generate_week_summary
from weekly_plan import EveryDayDifferent, SomeRepeats, WeeklyPlanner


def meal(name, meal_type, calories, ingredients):
    return {"name": name, "type": meal_type, "calories": calories, "protein": 20,
            "tags": [], "ingredients": ingredients}


POOLS = {
    "breakfast": [meal(f"b{i}", "breakfast", 300, ["oats", "milk"]) for i in range(8)],
    "lunch": [meal(f"l{i}", "lunch", 400, ["bread", "hummus"]) for i in range(8)],
    "dinner": [meal(f"d{i}", "dinner", 500, ["chicken breasts", "rice"]) for i in range(8)],
    "snack": [meal(f"s{i}", "snack", 150, ["apple"]) for i in range(5)],
}


class TestServings(unittest.TestCase):
    def build(self, schedule, people):
        random.seed(2)
        plan = WeeklyPlanner(POOLS, 1500, schedule).build()
        plan.people = people
        return plan

    def test_one_person_every_day_different(self):
        plan = self.build(EveryDayDifferent(), 1)
        self.assertEqual([plan.servings_to_cook(i, "dinner") for i in range(7)], [1] * 7)

    def test_leftovers_for_a_family(self):
        plan = self.build(SomeRepeats({"breakfast": 1, "lunch": 2, "dinner": 3}), 3)
        # dinners in blocks of 3, 2, 2 days -> cook 9, 6, 6 servings on the first day of each
        cooked = [plan.servings_to_cook(i, "dinner") for i in range(7)]
        self.assertEqual(cooked, [9, 0, 0, 6, 0, 6, 0])
        self.assertEqual(plan.servings_to_cook(0, "breakfast"), 21)
        text = plan.to_text()
        self.assertIn("Cook 9 servings (3 people x 3 days)", text)
        self.assertIn("Household of 3", text)

    def test_invalid_size(self):
        plan = self.build(EveryDayDifferent(), 1)
        for bad in (0, 21, 2.5):
            with self.assertRaises(ValueError):
                plan.people = bad

    def test_shopping_list_servings(self):
        plan = self.build(EveryDayDifferent(), 4)
        items = {i["name"]: i for i in ShoppingList(plan).items}
        self.assertEqual(items["rice"]["meals"], 7)          # eaten 7 times by you
        self.assertEqual(items["rice"]["servings"], 28)      # 7 dinners x 4 people
        self.assertIn("for 4 people", ShoppingList(plan).to_text())

    def test_summary_mentions_family(self):
        plan = self.build(SomeRepeats(), 2)
        text = generate_week_summary(plan, rng=random.Random(0))
        self.assertIn("Cooking for 2", text)


if __name__ == "__main__":
    unittest.main()
