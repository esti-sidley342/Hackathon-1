"""
Tests for kosher.py and the kosher option in plans.  Run with:  python -m unittest -v
"""

import random
import unittest

from kosher import (DAIRY, MEAT, MEAT_SWAP, NOT_KOSHER, PARVE, dairy_swaps,
                    kosher_category, kosher_ingredients)
from shopping_list import ShoppingList
from weekly_plan import SomeRepeats, WeeklyPlanner


class TestKosherCategory(unittest.TestCase):
    def check(self, ingredients, expected):
        self.assertEqual(kosher_category(ingredients)[0], expected, ingredients)

    def test_meat_dairy_parve(self):
        self.check(["chicken breasts", "olive oil", "garlic"], MEAT)
        self.check(["eggs", "milk", "flour"], DAIRY)
        self.check(["salmon fillets", "olive oil"], PARVE)
        self.check(["eggplant", "tomato"], PARVE)

    def test_meat_with_dairy_kept_with_swaps(self):
        self.check(["ground beef", "cheddar cheese"], MEAT_SWAP)
        self.check(["chicken breasts", "butter"], MEAT_SWAP)
        self.check(["cream of chicken soup", "rice"], MEAT_SWAP)
        self.check(["chicken", "ranch dressing"], MEAT_SWAP)

    def test_shellfish_not_kosher(self):
        for ingredients in (["prawns"], ["jumbo shrimp"], ["lobster tails"], ["mussels"], ["scallops"],
                            ["imitation crab sticks"], ["clamato juice"], ["oyster sauce"]):
            self.assertEqual(kosher_category(ingredients)[0], NOT_KOSHER, ingredients)
        # Words that only look like shellfish
        for ingredients in (["scalloped potatoes mix"], ["crabapples"], ["vegetarian oyster sauce"]):
            self.assertEqual(kosher_category(ingredients)[0], PARVE, ingredients)

    def test_meat_with_fish_not_kosher(self):
        self.check(["beef", "anchovy fillets"], NOT_KOSHER)

    def test_forbidden_foods(self):
        self.check(["bacon", "eggs"], NOT_KOSHER)
        self.check(["shrimp", "garlic"], NOT_KOSHER)
        self.check(["lump crabmeat", "corn"], NOT_KOSHER)
        self.check(["sausage", "peppers"], NOT_KOSHER)
        self.check(["gelatin", "fruit"], NOT_KOSHER)

    def test_kosher_versions(self):
        self.check(["turkey bacon", "eggs"], MEAT)
        self.check(["chicken sausage", "peppers"], MEAT)
        self.check(["vegetarian bacon bits", "lettuce"], PARVE)

    def test_not_fooled_by_similar_words(self):
        self.check(["hamburger buns", "ground beef"], MEAT)      # hamburger isn't ham
        self.check(["peanut butter", "banana"], PARVE)          # not dairy
        self.check(["chicken", "coconut milk"], MEAT)           # coconut milk is parve
        self.check(["soy milk", "oats"], PARVE)
        self.check(["butternut squash"], PARVE)
        self.check(["salmon", "butter", "lemon"], DAIRY)        # fish with dairy is fine
        self.check(["baking hens", "honey"], MEAT)
        self.check(["poblano chiles", "queso fresco"], DAIRY)


class TestSwaps(unittest.TestCase):
    def test_butter_and_cream(self):
        swaps = dict(dairy_swaps(["chicken", "butter", "heavy cream", "salt"]))
        self.assertEqual(swaps["butter"], "margarine")
        self.assertTrue(swaps["heavy cream"].startswith("parve cream"))
        self.assertNotIn("chicken", swaps)

    def test_specific_before_general(self):
        swaps = dict(dairy_swaps(["sour cream", "cream cheese", "buttermilk", "milk"]))
        self.assertEqual(swaps["sour cream"], "parve sour cream")
        self.assertEqual(swaps["cream cheese"], "parve cream cheese")
        self.assertIn("soy milk", swaps["buttermilk"])
        self.assertIn("soy", swaps["milk"])

    def test_non_dairy_not_swapped(self):
        self.assertEqual(dairy_swaps(["peanut butter", "coconut milk", "margarine"]), [])

    def test_kosher_ingredients(self):
        meal = {"kosher": MEAT_SWAP, "ingredients": ["chicken", "butter", "garlic"]}
        self.assertEqual(kosher_ingredients(meal), ["chicken", "margarine", "garlic"])
        dairy_meal = {"kosher": DAIRY, "ingredients": ["pasta", "butter"]}
        self.assertEqual(kosher_ingredients(dairy_meal), ["pasta", "butter"])   # no swap needed


def meal(name, meal_type, calories, category, ingredients):
    return {"name": name, "type": meal_type, "calories": calories, "protein": 10,
            "tags": [], "ingredients": ingredients, "kosher": category}


class TestKosherShoppingList(unittest.TestCase):
    def test_swaps_used_in_shopping_list(self):
        random.seed(4)
        pools = {
            "breakfast": [meal(f"b{i}", "breakfast", 300, DAIRY, ["oats", "milk"]) for i in range(3)],
            "lunch": [meal(f"l{i}", "lunch", 450, PARVE, ["rice", "beans"]) for i in range(3)],
            "dinner": [meal(f"d{i}", "dinner", 500, MEAT_SWAP, ["chicken", "butter"]) for i in range(3)],
            "snack": [meal("apple", "snack", 100, PARVE, ["apple"])],
        }
        plan = WeeklyPlanner(pools, 1600, SomeRepeats({"breakfast": 1, "lunch": 1, "dinner": 1}),
                             kosher=True).build()
        items = {i["name"]: i for i in ShoppingList(plan).items}
        self.assertIn("margarine", items)          # swapped in the meat dinner
        self.assertNotIn("butter", items)
        self.assertIn("milk", items)               # dairy breakfast keeps its milk
        self.assertIn("Kosher swaps: butter -> margarine", plan.to_text())

    def test_disclaimer_only_on_kosher_plans(self):
        random.seed(5)
        pools = {
            "breakfast": [meal(f"b{i}", "breakfast", 300, DAIRY, ["oats", "milk"]) for i in range(3)],
            "lunch": [meal(f"l{i}", "lunch", 450, PARVE, ["rice", "beans"]) for i in range(3)],
            "dinner": [meal(f"d{i}", "dinner", 500, MEAT, ["chicken"]) for i in range(3)],
            "snack": [meal("apple", "snack", 100, PARVE, ["apple"])],
        }
        schedule = SomeRepeats({"breakfast": 1, "lunch": 1, "dinner": 1})
        kosher_plan = WeeklyPlanner(pools, 1600, schedule, kosher=True).build()
        normal_plan = WeeklyPlanner(pools, 1600, schedule).build()
        for text in (kosher_plan.to_text(), ShoppingList(kosher_plan).to_text()):
            self.assertIn("it's up to you to check the kosher status", " ".join(text.split()))
        for text in (normal_plan.to_text(), ShoppingList(normal_plan).to_text()):
            self.assertNotIn("PLEASE NOTE", text)


if __name__ == "__main__":
    unittest.main()
