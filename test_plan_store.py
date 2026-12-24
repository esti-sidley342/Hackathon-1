"""Tests for saving and loading the accepted week and today's meals (plan_store.py)."""

import os
import tempfile
import unittest
from datetime import date, timedelta

from models import Meal
from plan_store import SavedWeek, TodayMeals, WeekStore
from tracking import FoodHistory
from shopping_list import ShoppingList
from weekly_plan import EveryDayDifferent, SomeRepeats, WeeklyPlan


def meal(name, meal_type, kcal, protein=10):
    return Meal.create({"name": name, "type": meal_type, "calories": kcal, "protein": protein,
                        "ingredients": ["onion", "garlic"], "tags": []})


def make_plan(schedule=None, people=2):
    breakfasts = [meal("Oats", "breakfast", 300), meal("Eggs", "breakfast", 250)]
    lunch = meal("Soup", "lunch", 400)
    dinners = [meal(f"Dinner {i}", "dinner", 500) for i in range(4)]
    snack = meal("Apple", "snack", 80)
    slots = [0, 0, 1, 1, 2, 2, 3]
    days = [{"breakfast": breakfasts[i // 4], "lunch": lunch, "dinner": dinners[slots[i]], "snacks": [snack]}
            for i in range(7)]
    return WeeklyPlan(days, 1500, schedule or SomeRepeats({"breakfast": 2, "lunch": 1, "dinner": 4}), people=people)


class SavedWeekTest(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "week.json")

    def tearDown(self):
        self.dir.cleanup()

    def test_round_trip_keeps_leftovers_and_totals(self):
        plan = make_plan()
        SavedWeek(plan, date(2026, 12, 22), "kosher", "Nice week", {"onion"}, True).save(self.path)
        week = SavedWeek.load(self.path)
        self.assertEqual(week.start, date(2026, 12, 22))
        self.assertEqual(week.diet, "kosher")
        self.assertEqual(week.summary, "Nice week")
        self.assertEqual(week.ticked, {"onion"})
        self.assertTrue(week.in_history)
        self.assertEqual(week.plan.people, 2)
        self.assertTrue(week.plan.is_leftover(1, "dinner"))       # same object on consecutive days
        self.assertFalse(week.plan.is_leftover(2, "dinner"))
        self.assertEqual([week.plan.day_total(i) for i in range(7)], [plan.day_total(i) for i in range(7)])
        self.assertEqual(week.plan.servings_to_cook(0, "dinner"), 4)  # 2 days x 2 people
        self.assertEqual(len(ShoppingList(week.plan).items), len(ShoppingList(plan).items))

    def test_schedule_is_kept(self):
        SavedWeek(make_plan(EveryDayDifferent()), date.today()).save(self.path)
        self.assertIsInstance(SavedWeek.load(self.path).plan.schedule, EveryDayDifferent)
        SavedWeek(make_plan(), date.today()).save(self.path)
        loaded = SavedWeek.load(self.path).plan.schedule
        self.assertIsInstance(loaded, SomeRepeats)
        self.assertEqual(loaded.distinct_meals("dinner"), 4)

    def test_which_day_is_today(self):
        week = SavedWeek(make_plan(), date(2026, 12, 21))
        self.assertEqual(week.day_index(date(2026, 12, 21)), 0)
        self.assertEqual(week.day_index(date(2026, 12, 27)), 6)
        self.assertIsNone(week.day_index(date(2026, 12, 28)))
        self.assertIsNone(week.day_index(date(2026, 12, 20)))
        self.assertTrue(week.is_current(date(2026, 12, 27)))
        self.assertFalse(week.is_current(date(2026, 12, 28)))
        self.assertEqual(week.day_name(1), "Tuesday")

    def test_missing_or_broken_file_gives_none(self):
        self.assertIsNone(SavedWeek.load(self.path))
        with open(self.path, "w") as f:
            f.write("{not json")
        self.assertIsNone(SavedWeek.load(self.path))


class WeekStoreTest(unittest.TestCase):
    """Planning next week ahead, replacing this week, and the food history."""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.paths = [os.path.join(self.dir.name, n) for n in ("week.json", "next.json", "history.json")]
        self.tuesday = date(2026, 12, 22)

    def tearDown(self):
        self.dir.cleanup()

    def store(self, today):
        return WeekStore(self.paths[0], self.paths[1], today)

    def history(self):
        return FoodHistory(self.paths[2])

    def dates(self, history):
        return sorted({e["date"] for e in history.entries})

    def test_plan_next_week_without_touching_this_week(self):
        store = self.store(self.tuesday)
        store.accept_this_week(SavedWeek(make_plan(), self.tuesday))
        self.assertEqual(store.next_start(), date(2026, 12, 29))
        store.accept_next_week(SavedWeek(make_plan(people=3)))
        self.assertEqual(store.current().start, self.tuesday)            # this week is unchanged
        self.assertEqual(store.upcoming().start, date(2026, 12, 29))
        self.assertEqual(store.upcoming().plan.people, 3)

    def test_next_week_takes_over_when_this_week_ends(self):
        store = self.store(self.tuesday)
        store.accept_this_week(SavedWeek(make_plan(), self.tuesday))
        store.accept_next_week(SavedWeek(make_plan(people=3)))
        later = self.store(date(2026, 12, 29))
        self.assertEqual(later.current().plan.people, 3)
        self.assertIsNone(later.upcoming())
        self.assertIsNone(self.store(date(2027, 1, 5)).current())        # and that one ends too

    def test_replacing_this_week_keeps_eaten_days_in_history(self):
        history = self.history()
        store = self.store(self.tuesday)
        store.accept_this_week(SavedWeek(make_plan(), self.tuesday), history, add_to_history=True)
        friday = date(2026, 12, 25)
        store = self.store(friday)
        store.accept_this_week(SavedWeek(make_plan(), friday), history, add_to_history=True)
        days = self.dates(history)
        self.assertEqual(days, [(self.tuesday + timedelta(days=i)).isoformat() for i in range(10)])
        # Tue-Thu of the old week stay, and the new week runs Fri 25 Dec to Thu 31 Dec
        per_day = [sum(1 for e in history.entries if e["date"] == d) for d in days]
        self.assertEqual(len(set(per_day)), 1)                             # no day counted twice

    def test_replacing_this_week_moves_next_week_on(self):
        history = self.history()
        store = self.store(self.tuesday)
        store.accept_this_week(SavedWeek(make_plan(), self.tuesday), history, add_to_history=True)
        store.accept_next_week(SavedWeek(make_plan(people=3)), history, add_to_history=True)
        friday = date(2026, 12, 25)
        self.store(friday).accept_this_week(SavedWeek(make_plan(), friday), history, add_to_history=True)
        upcoming = self.store(friday).upcoming()
        self.assertEqual(upcoming.start, date(2027, 1, 1))
        days = self.dates(history)
        expected = [(self.tuesday + timedelta(days=i)).isoformat() for i in range(17)]   # 22 Dec to 7 Jan
        self.assertEqual(days, expected)                                   # no day missing
        per_day = [sum(1 for e in history.entries if e["date"] == d) for d in self.dates(history)]
        self.assertEqual(len(set(per_day)), 1)

    def test_replanning_next_week_replaces_only_next_week(self):
        history = self.history()
        store = self.store(self.tuesday)
        store.accept_this_week(SavedWeek(make_plan(), self.tuesday), history, add_to_history=True)
        store.accept_next_week(SavedWeek(make_plan()), history, add_to_history=True)
        store.accept_next_week(SavedWeek(make_plan(people=4)), history, add_to_history=True)
        self.assertEqual(store.upcoming().plan.people, 4)
        self.assertEqual(len(history), 2 * 7 * 4)                          # 2 weeks x 7 days x 4 meals

    def test_ticks_saved_to_the_right_week(self):
        store = self.store(self.tuesday)
        store.accept_this_week(SavedWeek(make_plan(), self.tuesday))
        store.accept_next_week(SavedWeek(make_plan()))
        upcoming = store.upcoming()
        upcoming.ticked.add("onion")
        store.save(upcoming)
        self.assertEqual(store.upcoming().ticked, {"onion"})
        self.assertEqual(store.current().ticked, set())


class TodayMealsTest(unittest.TestCase):
    def test_save_add_and_new_day_clears(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "today.json")
            today = TodayMeals(path, date(2026, 12, 22))
            today.add(meal("Oats", "breakfast", 300, 12))
            today.add(meal("Soup", "lunch", 400, 20))
            today.save()
            again = TodayMeals(path, date(2026, 12, 22))
            self.assertEqual(len(again), 2)
            self.assertEqual(again.total(), 700)
            self.assertEqual(again.total("protein"), 32)
            again.remove(0)
            self.assertEqual([m["name"] for m in again.meals], ["Soup"])
            self.assertEqual(len(TodayMeals(path, date(2026, 12, 22) + timedelta(days=1))), 0)


if __name__ == "__main__":
    unittest.main()
