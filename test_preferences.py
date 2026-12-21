"""
Tests for ingredients.py and preferences.py.  Run with:  python -m unittest -v
"""

import unittest

from ingredients import find_main_ingredients, word_regex
from preferences import FoodPreferences


def meal(name, ingredients):
    return {"name": name, "type": "dinner", "calories": 400, "protein": 20,
            "tags": [], "ingredients": ingredients}


SALMON = meal("Lemon salmon", ["salmon fillets", "lemon", "butter", "dill"])
CURRY = meal("Chickpea curry", ["chickpeas", "coconut milk", "cilantro", "rice"])
PASTA = meal("Mushroom pasta", ["penne pasta", "mushrooms", "parmesan cheese"])
SATAY = meal("Chicken satay", ["chicken breasts", "peanut butter", "soy sauce"])


class TestIngredientGroups(unittest.TestCase):
    def test_groups_found(self):
        self.assertEqual(find_main_ingredients(SALMON["ingredients"]),
                         ["Fish & seafood", "Dairy & cheese"])

    def test_exceptions(self):
        # coconut milk isn't dairy, peanut butter isn't dairy, eggplant isn't eggs
        self.assertNotIn("Dairy & cheese", find_main_ingredients(CURRY["ingredients"]))
        self.assertEqual(find_main_ingredients(["peanut butter"]), ["Nuts"])
        self.assertEqual(find_main_ingredients(["eggplant"]), [])

    def test_free_text_plurals(self):
        self.assertTrue(word_regex("tomatoes").search("cherry tomato"))
        self.assertTrue(word_regex("berry").search("mixed berries"))
        self.assertFalse(word_regex("pea").search("peanuts"))
        self.assertFalse(word_regex("egg").search("eggplant"))


class TestFoodPreferences(unittest.TestCase):
    def test_avoid_group(self):
        prefs = FoodPreferences(avoid_groups=["Fish & seafood"])
        self.assertFalse(prefs.allows(SALMON))
        self.assertTrue(prefs.allows(CURRY))

    def test_avoid_free_text(self):
        prefs = FoodPreferences(avoid_words="Cilantro, olives")
        self.assertFalse(prefs.allows(CURRY))
        self.assertTrue(prefs.allows(PASTA))

    def test_favourites(self):
        prefs = FoodPreferences(favourite_groups=["Mushrooms"], favourite_words=["lemon"])
        self.assertEqual(prefs.favourite_matches(PASTA), ["Mushrooms"])
        self.assertEqual(prefs.favourite_matches(SALMON), ["lemon"])
        self.assertEqual(prefs.weight(PASTA), FoodPreferences.FAVOURITE_WEIGHT)
        self.assertEqual(prefs.weight(SATAY), 1)

    def test_filter_meals(self):
        prefs = FoodPreferences(avoid_groups=["Nuts", "Chicken"])
        self.assertEqual(prefs.filter_meals([SALMON, CURRY, PASTA, SATAY]), [SALMON, CURRY, PASTA])

    def test_cannot_be_favourite_and_avoided(self):
        prefs = FoodPreferences(favourite_groups=["Rice"])
        prefs.add_avoid_groups(["Rice"])
        self.assertEqual(prefs.favourite_groups, [])
        self.assertEqual(prefs.avoid_groups, ["Rice"])

    def test_unknown_group_rejected(self):
        with self.assertRaises(ValueError):
            FoodPreferences(favourite_groups=["Pizza"])

    def test_lists_are_read_only_copies(self):
        prefs = FoodPreferences(avoid_groups=["Pork"])
        prefs.avoid_groups.append("Beef")          # changes a copy, not the object
        self.assertEqual(prefs.avoid_groups, ["Pork"])

    def test_save_and_load(self):
        prefs = FoodPreferences(["Rice"], ["Pork"], "lemon", ["olives"])
        copy = FoodPreferences.from_dict(prefs.to_dict())
        self.assertEqual(copy.to_dict(), prefs.to_dict())

    def test_empty(self):
        self.assertTrue(FoodPreferences().is_empty)
        self.assertTrue(FoodPreferences().allows(SALMON))


if __name__ == "__main__":
    unittest.main()
