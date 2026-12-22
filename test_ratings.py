"""
Tests for ratings.py, recommender.py and meal ratings in weekly plans.
Run with:  python -m unittest -v
"""

import os
import random
import tempfile
import unittest
from datetime import date, timedelta

from preferences import FoodPreferences
from ratings import MealRatings
from recommender import Recommender
from tracking import FoodHistory
from weekly_plan import EveryDayDifferent, SomeRepeats, WeeklyPlanner

TODAY = date(2026, 12, 22)


def meal(name, groups=(), ingredients=(), meal_type="dinner", calories=500):
    return {"name": name, "type": meal_type, "calories": calories, "protein": 25, "tags": [],
            "main_ingredients": list(groups), "ingredients": list(ingredients)}


SALMON = meal("Lemon salmon", ["Fish & seafood"], ["salmon fillets", "lemon", "dill"])
CURRY = meal("Chickpea curry", ["Beans & lentils"], ["chickpeas", "coconut milk", "spinach"])
STEW = meal("Beef stew", ["Beef", "Potatoes"], ["beef", "potatoes", "carrots"])
NEW_FISH = meal("Grilled trout", ["Fish & seafood"], ["trout", "lemon", "dill"])
NEW_BEEF = meal("Beef chilli", ["Beef"], ["beef", "kidney beans", "carrots"])


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.ratings = MealRatings(os.path.join(self.tmp.name, "r.json"))
        self.history = FoodHistory(os.path.join(self.tmp.name, "h.json"))

    def tearDown(self):
        self.tmp.cleanup()

    def eaten(self, m, weeks_ago):
        self.history.add_meals([m], "weekly plan", TODAY - timedelta(weeks=weeks_ago))

    def rec(self, **kw):
        return Recommender(FoodPreferences(), self.ratings, self.history, today=TODAY, **kw)


class TestMealRatings(Base):
    def test_rate_and_replace(self):
        self.ratings.rate(SALMON, 4)
        self.ratings.rate(SALMON, 5)
        self.assertEqual(self.ratings.stars("Lemon salmon"), 5)
        self.assertEqual(len(self.ratings), 1)

    def test_invalid(self):
        with self.assertRaises(ValueError):
            self.ratings.rate(SALMON, 6)

    def test_save_and_load(self):
        self.ratings.rate(CURRY, 3)
        self.ratings.save()
        again = MealRatings(os.path.join(self.tmp.name, "r.json"))
        self.assertEqual(again.stars("Chickpea curry"), 3)


class TestRatingRules(Base):
    def test_1_never_again(self):
        self.ratings.rate(STEW, 1)
        self.eaten(STEW, 52)
        self.assertFalse(self.rec().allows(STEW))
        self.assertFalse(self.rec(cooldowns=False).allows(STEW))    # not even in searches

    def test_2_wait_eight_weeks(self):
        self.ratings.rate(CURRY, 2)
        self.eaten(CURRY, 3)
        self.assertFalse(self.rec().allows(CURRY))
        self.assertTrue(self.rec(cooldowns=False).allows(CURRY))    # still findable in search
        self.history = FoodHistory(os.path.join(self.tmp.name, "other.json"))
        self.eaten(CURRY, 9)
        self.assertTrue(self.rec().allows(CURRY))

    def test_3_once_a_month(self):
        self.ratings.rate(SALMON, 3)
        self.eaten(SALMON, 2)
        self.assertFalse(self.rec().allows(SALMON))                # too soon
        self.history = FoodHistory(os.path.join(self.tmp.name, "other.json"))
        self.eaten(SALMON, 5)
        rec = self.rec()
        self.assertTrue(rec.allows(SALMON))
        self.assertGreater(rec.weight(SALMON), 1)                  # and boosted once it's due

    def test_4_regular_and_5_weekly(self):
        self.ratings.rate(SALMON, 4)
        self.ratings.rate(CURRY, 5)
        self.eaten(SALMON, 0)
        self.eaten(CURRY, 0)
        rec = self.rec()
        self.assertTrue(rec.allows(SALMON))                        # no waiting
        self.assertGreater(rec.weight(CURRY), rec.weight(SALMON))  # 5 > 4 > unrated
        self.assertGreater(rec.weight(SALMON), 1)
        self.assertTrue(rec.must_include(CURRY))
        self.assertFalse(rec.must_include(SALMON))

    def test_avoided_food_beats_rating(self):
        self.ratings.rate(SALMON, 5)
        rec = Recommender(FoodPreferences(avoid_groups=["Fish & seafood"]), self.ratings,
                          self.history, today=TODAY)
        self.assertFalse(rec.allows(SALMON))


class TestLearning(Base):
    def test_new_meals_follow_ingredient_tastes(self):
        self.ratings.rate(SALMON, 5)      # loves fish with lemon and dill
        self.ratings.rate(STEW, 1)        # doesn't want beef stew again
        rec = self.rec()
        self.assertGreater(rec.weight(NEW_FISH), 1)
        self.assertLess(rec.weight(NEW_BEEF), 1)
        self.assertIn("has ingredients you've rated highly", rec.favourite_matches(NEW_FISH))

    def test_top_tastes(self):
        self.ratings.rate(SALMON, 5)
        self.ratings.rate(NEW_FISH, 5)
        self.ratings.rate(STEW, 1)
        self.ratings.rate(NEW_BEEF, 1)
        liked, disliked = self.rec().top_tastes()
        self.assertIn("Fish & seafood", liked)
        self.assertIn("lemons", liked)
        self.assertIn("Beef", disliked)
        self.assertNotIn("salmon fillets", liked)       # only in one rated meal

    def test_no_ratings_no_effect(self):
        self.assertEqual(self.rec().weight(NEW_FISH), 1)


class TestWeeklyPlanWithRatings(Base):
    def pools(self):
        return {
            "breakfast": [meal(f"b{i}", meal_type="breakfast", calories=300) for i in range(10)],
            "lunch": [meal(f"l{i}", meal_type="lunch", calories=450) for i in range(10)],
            "dinner": [meal(f"d{i}", calories=500) for i in range(10)],
            "snack": [meal(f"s{i}", meal_type="snack", calories=150) for i in range(5)],
        }

    def test_five_star_in_every_week(self):
        pools = self.pools()
        self.ratings.rate(pools["dinner"][7], 5)
        for seed in range(10):
            random.seed(seed)
            plan = WeeklyPlanner(pools, 1800, EveryDayDifferent(), self.rec()).build()
            self.assertIn("d7", [d["dinner"]["name"] for d in plan.days])

    def test_one_star_never_planned(self):
        pools = self.pools()
        for i in range(5):
            self.ratings.rate(pools["dinner"][i], 1)
        rec = self.rec()
        pools = {t: rec.filter_meals(p) for t, p in pools.items()}
        random.seed(1)
        plan = WeeklyPlanner(pools, 1800, SomeRepeats({"dinner": 4}), rec).build()
        names = {d["dinner"]["name"] for d in plan.days}
        self.assertFalse(names & {"d0", "d1", "d2", "d3", "d4"})


if __name__ == "__main__":
    unittest.main()
