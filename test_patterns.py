"""
Tests for patterns.py, the recommender's use of them, and summary.py.
Run with:  python -m unittest -v
"""

import csv
import os
import random
import tempfile
import unittest
from datetime import date

from models import Meal
from patterns import Patterns
from preferences import FoodPreferences
from ratings import MealRatings
from recommender import Recommender
from summary import generate_week_summary
from tracking import FoodHistory
from weekly_plan import EveryDayDifferent, WeeklyPlanner

TODAY = date(2026, 12, 22)


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


def dinner(i, name, groups, calories=500):
    return Meal.create({"id": i, "name": name, "type": "dinner", "calories": calories,
                        "protein": 30, "main_ingredients": groups, "ingredients": []})


LASAGNA = dinner(1, "Lasagna", ["Pasta & noodles", "Beef"])
SPAGHETTI = dinner(2, "Spaghetti", ["Pasta & noodles", "Beef"])
CURRY = dinner(3, "Lentil curry", ["Beans & lentils"])
TOFU = dinner(4, "Tofu stir fry", ["Tofu & soy"])
CHICKEN = dinner(5, "Roast chicken", ["Chicken"])
UNKNOWN = dinner(6, "Mystery bake", ["Chicken"])


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        d = self.tmp.name
        write_csv(os.path.join(d, "recipe_stats.csv"), ["id", "n_reviews", "avg_rating"],
                  [[1, 120, 4.9], [2, 3, 4.0], [3, 60, 2.0], [4, 0, ""], [5, 1, 5.0]])
        write_csv(os.path.join(d, "recipe_next.csv"),
                  ["recipe_id", "name", "next_id", "next_name", "count"],
                  [[1, "Lasagna", 2, "Spaghetti", 12], [1, "Lasagna", 3, "Lentil curry", 2]])
        write_csv(os.path.join(d, "group_transitions.csv"),
                  ["from_group", "to_group", "count", "prob", "lift"],
                  [["Beans & lentils", "Tofu & soy", 500, 0.1, 2.0],
                   ["Tofu & soy", "Beans & lentils", 500, 0.1, 1.9],
                   ["Chicken", "Tofu & soy", 500, 0.02, 0.5]])
        self.patterns = Patterns.load(d)

    def tearDown(self):
        self.tmp.cleanup()


class TestPatterns(Base):
    def test_missing_files(self):
        self.assertIsNone(Patterns.load(os.path.join(self.tmp.name, "nope")))

    def test_popularity(self):
        self.assertEqual(self.patterns.popularity(LASAGNA), (120, 4.9))
        self.assertGreater(self.patterns.popularity_factor(LASAGNA), 1.3)    # popular and loved
        self.assertLess(self.patterns.popularity_factor(CURRY), 1.0)         # popular but disliked
        self.assertEqual(self.patterns.popularity_factor(UNKNOWN), 1.0)

    def test_made_next(self):
        self.assertEqual(self.patterns.made_next("Lasagna"), ["Spaghetti", "Lentil curry"])
        self.assertEqual(self.patterns.made_next("Nothing"), [])

    def test_transitions(self):
        self.assertEqual(self.patterns.transition_score(CURRY, TOFU), 2.0)
        self.assertLess(self.patterns.transition_score(LASAGNA, SPAGHETTI), 1.0)  # same groups
        self.assertEqual(self.patterns.transition_score(LASAGNA, CURRY), 1.0)     # no data

    def test_order_follows_patterns(self):
        order = self.patterns.order([CHICKEN, TOFU, LASAGNA, CURRY])
        names = [m["name"] for m in order]
        i, j = names.index("Lentil curry"), names.index("Tofu stir fry")
        self.assertEqual(abs(i - j), 1)              # the strong pair ends up side by side
        self.assertEqual(len(order), 4)


class TestRecommenderWithPatterns(Base):
    def make(self, history_meals=()):
        history = FoodHistory(os.path.join(self.tmp.name, "h.json"))
        history.add_meals(list(history_meals), "weekly plan", TODAY)
        ratings = MealRatings(os.path.join(self.tmp.name, "r.json"))
        return Recommender(FoodPreferences(), ratings, history, today=TODAY, patterns=self.patterns)

    def test_made_next_boost_and_reason(self):
        rec = self.make([LASAGNA])
        self.assertGreater(rec.weight(SPAGHETTI), self.make().weight(SPAGHETTI))
        self.assertIn("after Lasagna", rec.reason(SPAGHETTI))

    def test_popular_reason(self):
        self.assertIn("4.9 stars from 120 reviews", self.make().reason(LASAGNA))

    def test_ratings_still_come_first(self):
        rec = self.make()
        rec.ratings.rate(SPAGHETTI, 5)
        self.assertEqual(rec.reason(SPAGHETTI), "one of your 5-star favourites")


class TestSummary(Base):
    def test_summary_mentions_the_personal_bits(self):
        random.seed(0)
        pools = {
            "breakfast": [Meal.create({"name": f"b{i}", "type": "breakfast", "calories": 300})
                          for i in range(8)],
            "lunch": [Meal.create({"name": f"l{i}", "type": "lunch", "calories": 400}) for i in range(8)],
            "dinner": [LASAGNA, SPAGHETTI, CURRY, TOFU, CHICKEN,
                       dinner(7, "Fish pie", ["Fish & seafood"]), dinner(8, "Bean chili", ["Beans & lentils"])],
            "snack": [Meal.create({"name": "apple", "type": "snack", "calories": 100})],
        }
        history = FoodHistory(os.path.join(self.tmp.name, "h.json"))
        ratings = MealRatings(os.path.join(self.tmp.name, "r.json"))
        ratings.rate(CHICKEN, 5)
        rec = Recommender(FoodPreferences(), ratings, history, today=TODAY, patterns=self.patterns)
        plan = WeeklyPlanner(pools, 1500, EveryDayDifferent(), rec).build()
        text = generate_week_summary(plan, rec, {"goal": "lose"}, rng=random.Random(1))
        self.assertIn("lose weight", text)
        self.assertIn("Roast chicken", text)              # the 5-star meal is called out
        self.assertIn("1500 kcal", text)
        self.assertIn("Rate your meals", text)            # few ratings yet


if __name__ == "__main__":
    unittest.main()
