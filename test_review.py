"""
Tests for reviewing a weekly plan: alternatives, swapping meals (with leftovers),
new snacks, and excluding rejected recipes.  Run with:  python -m unittest -v
"""

import random
import unittest

from shopping_list import ShoppingList
from weekly_plan import EveryDayDifferent, SomeRepeats, WeeklyPlanner


def meal(name, meal_type, calories, ingredients=()):
    return {"name": name, "type": meal_type, "calories": calories, "protein": 20,
            "tags": [], "ingredients": list(ingredients)}


def pools():
    return {
        "breakfast": [meal(f"b{i}", "breakfast", 300) for i in range(10)],
        "lunch": [meal(f"l{i}", "lunch", 400 + i * 10) for i in range(12)],
        "dinner": [meal(f"d{i}", "dinner", 450 + i * 10, [f"ingredient{i}"]) for i in range(12)]
                  + [meal("huge dinner", "dinner", 800)],
        "snack": [meal(f"s{i}", "snack", 100 + i * 20) for i in range(8)],
    }


class TestReview(unittest.TestCase):
    def setUp(self):
        random.seed(7)
        self.planner = WeeklyPlanner(pools(), 1500, EveryDayDifferent())
        self.plan = self.planner.build()

    def test_alternatives_fit_and_are_new(self):
        room = self.planner.calorie_room(self.plan, 2, "dinner")
        in_week = {m["name"] for m in self.plan.unique_recipes()}
        alts = self.planner.alternatives(self.plan, 2, "dinner", n=5)
        self.assertTrue(alts)
        for m in alts:
            self.assertLessEqual(m["calories"], room)
            self.assertNotIn(m["name"], in_week)
        self.assertEqual(len({m["name"] for m in alts}), len(alts))     # no duplicates

    def test_exclude(self):
        first = self.planner.alternatives(self.plan, 2, "dinner", n=3)
        more = self.planner.alternatives(self.plan, 2, "dinner", n=3, exclude={m["name"] for m in first})
        self.assertFalse({m["name"] for m in first} & {m["name"] for m in more})

    def test_swap_keeps_day_under_target(self):
        new = self.planner.alternatives(self.plan, 3, "lunch", n=1)[0]
        changed = self.planner.swap(self.plan, 3, "lunch", new)
        self.assertEqual(changed, [3])
        self.assertIs(self.plan.days[3]["lunch"], new)
        self.assertLessEqual(self.plan.day_total(3), 1500)
        self.assertTrue(self.plan.edited)

    def test_new_snacks_avoid_old_ones(self):
        old = [s["name"] for s in self.plan.days[1]["snacks"]]
        self.planner.refit_snacks(self.plan, 1, avoid=old)
        self.assertFalse(set(old) & {s["name"] for s in self.plan.days[1]["snacks"]})
        self.assertLessEqual(self.plan.day_total(1), 1500)

    def test_shopping_list_follows_swap(self):
        old = self.plan.days[0]["dinner"]
        new = self.planner.alternatives(self.plan, 0, "dinner", n=1)[0]
        self.planner.swap(self.plan, 0, "dinner", new)
        items = {i["name"] for i in ShoppingList(self.plan).items}
        self.assertIn(new["ingredients"][0], items)
        self.assertNotIn(old["ingredients"][0], items)

    def test_excluded_recipe_not_offered(self):
        self.planner.exclude_recipe("d11")
        for _ in range(20):
            names = {m["name"] for m in self.planner.alternatives(self.plan, 2, "dinner", n=5)}
            self.assertNotIn("d11", names)


class TestSwapLeftovers(unittest.TestCase):
    def test_swap_changes_every_leftover_day(self):
        random.seed(3)
        planner = WeeklyPlanner(pools(), 1500, SomeRepeats({"breakfast": 1, "lunch": 2, "dinner": 3}))
        plan = planner.build()
        current = plan.days[0]["dinner"]
        shared = plan.days_with("dinner", current)
        self.assertGreater(len(shared), 1)                        # it's eaten as leftovers
        new = planner.alternatives(plan, 0, "dinner", n=1)[0]
        changed = planner.swap(plan, 0, "dinner", new)
        self.assertEqual(changed, shared)
        for i in shared:
            self.assertIs(plan.days[i]["dinner"], new)
            self.assertLessEqual(plan.day_total(i), 1500)
        self.assertTrue(plan.is_leftover(shared[1], "dinner"))   # still shown as leftovers


if __name__ == "__main__":
    unittest.main()
