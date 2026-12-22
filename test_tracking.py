"""
Tests for tracking.py and charts.py.  Run with:  python -m unittest -v
"""

import os
import tempfile
import unittest
from datetime import date

from tracking import FoodHistory, WeightLog

try:
    import matplotlib
    matplotlib.use("Agg")            # draw to files only - no windows during tests
    import charts
except ImportError:
    charts = None


def meal(name, groups, ingredients):
    return {"name": name, "type": "dinner", "calories": 500, "protein": 30,
            "main_ingredients": groups, "ingredients": ingredients}


class TempDirTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()

    def tearDown(self):
        self.tmp.cleanup()

    def path(self, name):
        return os.path.join(self.tmp.name, name)


class TestWeightLog(TempDirTest):
    def test_add_sorts_and_replaces_same_date(self):
        log = WeightLog(self.path("w.json"))
        log.add(70, date(2026, 12, 15))
        log.add(71, date(2026, 12, 1))
        log.add(69.5, date(2026, 12, 15))          # replaces the 70
        self.assertEqual([e["weight_kg"] for e in log.entries], [71, 69.5])
        self.assertEqual(log.change(), -1.5)

    def test_validation(self):
        log = WeightLog(self.path("w.json"))
        with self.assertRaises(ValueError):
            log.add(500)

    def test_save_and_load(self):
        log = WeightLog(self.path("w.json"))
        log.add(68.2, date(2026, 12, 22))
        log.save()
        self.assertEqual(WeightLog(self.path("w.json")).latest()["weight_kg"], 68.2)

    def test_entries_are_copies(self):
        log = WeightLog(self.path("w.json"))
        log.add(68, date(2026, 12, 22))
        log.entries[0]["weight_kg"] = 1
        self.assertEqual(log.latest()["weight_kg"], 68)


class TestFoodHistory(TempDirTest):
    def setUp(self):
        super().setUp()
        self.history = FoodHistory(self.path("h.json"))
        self.history.add_meals([
            meal("Salmon rice", ["Fish & seafood", "Rice"], ["salmon", "rice", "salt"]),
            meal("Salmon rice", ["Fish & seafood", "Rice"], ["salmon", "rice", "salt"]),
            meal("Chicken salad", ["Chicken"], ["chicken breasts", "lettuce", "olive oil"]),
        ], "weekly plan")

    def test_top_recipes(self):
        self.assertEqual(self.history.top_recipes(1), [("Salmon rice", 2)])

    def test_top_groups(self):
        self.assertEqual(dict(self.history.top_groups())["Fish & seafood"], 2)

    def test_top_ingredients_skip_basics(self):
        names = dict(self.history.top_ingredients())
        self.assertEqual(names["salmon"], 2)
        self.assertNotIn("salt", names)
        self.assertNotIn("olive oil", names)


@unittest.skipIf(charts is None, "matplotlib/seaborn not installed")
class TestCharts(TempDirTest):
    def test_weight_chart_file(self):
        entries = [{"date": "2026-12-01", "weight_kg": 70}, {"date": "2026-12-08", "weight_kg": 69.4}]
        profile = {"height_cm": 165, "daily_limit": 1500, "maintenance": 2000}
        path = charts.weight_chart(entries, profile, self.path("weight.png"), show=False)
        self.assertGreater(os.path.getsize(path), 10_000)

    def test_expected_weekly_change(self):
        self.assertAlmostEqual(charts.expected_weekly_change({"daily_limit": 1500, "maintenance": 2000}),
                               -500 * 7 / 7700)
        self.assertIsNone(charts.expected_weekly_change({}))

    def test_popular_foods_chart_file(self):
        history = FoodHistory(self.path("h.json"))
        history.add_meals([meal("Salmon rice", ["Rice"], ["salmon", "rice"])], "day plan")
        path = charts.popular_foods_chart(history, self.path("foods.png"), show=False)
        self.assertGreater(os.path.getsize(path), 10_000)

    def test_empty_inputs(self):
        with self.assertRaises(ValueError):
            charts.weight_chart([], show=False)
        with self.assertRaises(ValueError):
            charts.popular_foods_chart(FoodHistory(self.path("empty.json")), show=False)


if __name__ == "__main__":
    unittest.main()
