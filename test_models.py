"""
Tests for models.py (the Meal class hierarchy).  Run with:  python -m unittest -v
"""

import json
import unittest

from models import Breakfast, Dinner, Lunch, Meal, Snack


class TestMealClasses(unittest.TestCase):
    def test_create_picks_subclass(self):
        self.assertIsInstance(Meal.create({"name": "Oats", "type": "breakfast", "calories": 300}), Breakfast)
        self.assertIsInstance(Meal.create({"name": "Soup", "type": "lunch", "calories": 300}), Lunch)
        self.assertIsInstance(Meal.create({"name": "Stew", "type": "dinner", "calories": 500}), Dinner)
        self.assertIsInstance(Meal.create({"name": "Apple", "type": "snack", "calories": 90}), Snack)

    def test_inheritance(self):
        for cls in (Breakfast, Lunch, Dinner, Snack):
            self.assertTrue(issubclass(cls, Meal))
            self.assertTrue(issubclass(cls, dict))

    def test_still_works_like_a_dict(self):
        meal = Meal.create({"name": "Stew", "type": "dinner", "calories": 500, "protein": 30})
        self.assertEqual(meal["calories"], 500)
        self.assertEqual(meal.calories, 500)
        self.assertEqual(json.loads(json.dumps(meal))["name"], "Stew")

    def test_polymorphic_limits(self):
        # Same 1800 kcal day, different limit per meal type
        limits = {cls.__name__: cls({"name": "x"}).calorie_limit(1800)
                  for cls in (Breakfast, Lunch, Dinner, Snack)}
        self.assertEqual(limits, {"Breakfast": 630, "Lunch": 810, "Dinner": 810, "Snack": 450})
        self.assertTrue(Dinner({"name": "x", "calories": 800}).fits(1800))
        self.assertFalse(Snack({"name": "x", "calories": 500}).fits(1800))

    def test_polymorphic_tips(self):
        quick = Breakfast({"name": "Toast", "calories": 200, "minutes": 5})
        slow = Dinner({"name": "Brisket", "calories": 600, "minutes": 240})
        light = Snack({"name": "Apple", "calories": 95})
        self.assertIn("quick", quick.describe())
        self.assertIn("slow cook", slow.describe())
        self.assertIn("light bite", light.describe())

    def test_protein_density(self):
        self.assertEqual(Dinner({"name": "Chicken", "calories": 400, "protein": 40}).protein_per_100kcal, 10.0)

    def test_validation(self):
        with self.assertRaises(ValueError):
            Meal.create({"name": "Mystery", "type": "brunch"})
        with self.assertRaises(ValueError):
            Dinner({"calories": 300})                       # no name
        with self.assertRaises(ValueError):
            Dinner({"name": "x", "calories": -5})

    def test_type_is_fixed_by_class(self):
        self.assertEqual(Lunch({"name": "Wrap", "type": "dinner"})["type"], "lunch")


if __name__ == "__main__":
    unittest.main()
