#!/usr/bin/env python3
"""
Prepare the Food.com dataset for the meal planner.

Reads data/RAW_recipes.csv (from Kaggle: "Food.com Recipes and User Interactions")
and writes data/recipes_clean.csv with one row per usable recipe:

    id, name, type, calories, protein, tags, ingredients, minutes

- type is breakfast / lunch / dinner / snack, taken from the recipe's Food.com tags
- calories are per serving, as given by Food.com
- protein is converted from "% daily value" to grams (daily value = 50 g)
- tags keeps only vegetarian / vegan / gluten-free
- recipes with no meal type, or unrealistic nutrition values, are skipped

Run once:  python prepare_dataset.py
"""

import ast
import csv
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
RAW_FILE = os.path.join(HERE, "data", "RAW_recipes.csv")
CLEAN_FILE = os.path.join(HERE, "data", "recipes_clean.csv")

PROTEIN_DAILY_VALUE_G = 50
DIET_TAGS = ["vegetarian", "vegan", "gluten-free"]

# Food.com tag -> our meal type, checked in this order
TYPE_TAGS = [
    ("breakfast", "breakfast"),
    ("brunch", "breakfast"),
    ("lunch", "lunch"),
    ("snacks", "snack"),
    ("main-dish", "dinner"),
]

# Sensible limits per serving, to drop data-entry errors
MIN_CALORIES = {"breakfast": 80, "lunch": 120, "dinner": 150, "snack": 30}
MAX_CALORIES = {"breakfast": 500, "lunch": 1100, "dinner": 1100, "snack": 500}
MAX_PROTEIN_G = 150

# Food.com diet tags are added by users and are sometimes wrong, so we
# double-check them against the ingredient list.
MEAT_FISH_WORDS = [
    "chicken", "beef", "pork", "bacon", "ham", "sausage", "turkey", "lamb", "veal",
    "steak", "mince", "meat", "prosciutto", "salami", "pepperoni", "chorizo", "duck",
    "fish", "salmon", "tuna", "cod", "tilapia", "halibut", "anchov", "shrimp", "prawn",
    "crab", "lobster", "scallop", "clam", "mussel", "oyster", "gelatin", "lard",
    "anchovy", "worcestershire",
]
MEAT_EXCEPTIONS = ["vegetarian", "vegan", "meatless", "veggie", "soy chicken", "eggplant",
                   "imitation", "plant-based", "fish sauce substitute", "coconut meat"]
ANIMAL_PRODUCT_WORDS = [
    "egg", "milk", "butter", "cheese", "cream", "yogurt", "yoghurt", "honey", "whey",
    "ghee", "mayonnaise", "buttermilk", "parmesan", "mozzarella", "cheddar", "ricotta",
]
VEGAN_EXCEPTIONS = ["eggplant", "soy milk", "almond milk", "rice milk", "oat milk",
                    "coconut milk", "coconut cream", "peanut butter", "almond butter",
                    "vegan", "soy yogurt", "nut butter", "cashew butter", "apple butter",
                    "cream of tartar", "non-dairy", "dairy-free", "egg replacer"]
GLUTEN_WORDS = ["flour", "wheat", "bread", "pasta", "noodle", "spaghetti", "macaroni",
                "barley", "rye", "couscous", "tortilla", "cracker", "breadcrumb", "pita",
                "bun", "biscuit", "soy sauce", "beer", "bulgur", "semolina", "seitan"]
GLUTEN_EXCEPTIONS = ["gluten-free", "gluten free", "rice flour", "almond flour", "coconut flour",
                     "corn tortilla", "rice noodle", "buckwheat", "tamari", "cornflour",
                     "chickpea flour", "potato flour", "tapioca flour", "rice pasta"]


VEGAN_EXCEPTIONS += ["butternut", "butter bean", "honeydew"]
_pattern_cache = {}


def has_word(ingredients, words, exceptions):
    """True if any ingredient has a word starting with one of `words`
    (so 'cod' matches 'cod fillet' but not 'avocado'), ignoring exception phrases."""
    key = tuple(words)
    if key not in _pattern_cache:
        _pattern_cache[key] = re.compile(r"\b(" + "|".join(map(re.escape, words)) + ")")
    pattern = _pattern_cache[key]
    for ing in ingredients:
        ing = ing.lower()
        if any(e in ing for e in exceptions):
            continue
        if pattern.search(ing):
            return True
    return False


def check_diet_tags(diet, ingredients):
    diet = list(diet)
    if "vegan" in diet and "vegetarian" not in diet:
        diet.insert(0, "vegetarian")   # every vegan meal is also vegetarian
    if has_word(ingredients, MEAT_FISH_WORDS, MEAT_EXCEPTIONS):
        diet = [d for d in diet if d not in ("vegetarian", "vegan")]
    if "vegan" in diet and has_word(ingredients, ANIMAL_PRODUCT_WORDS, VEGAN_EXCEPTIONS):
        diet.remove("vegan")
    if "gluten-free" in diet and has_word(ingredients, GLUTEN_WORDS, GLUTEN_EXCEPTIONS):
        diet.remove("gluten-free")
    return diet


def parse_list(text):
    try:
        value = ast.literal_eval(text)
        return value if isinstance(value, list) else []
    except (ValueError, SyntaxError):
        return []


def clean_name(name):
    name = re.sub(r"\s+", " ", name or "").strip()
    return name.title()


def meal_type_from_tags(tags):
    tag_set = set(tags)
    for tag, meal_type in TYPE_TAGS:
        if tag in tag_set:
            return meal_type
    return None


def main():
    if not os.path.exists(RAW_FILE):
        sys.exit(f"Can't find {RAW_FILE}.\nUnzip RAW_recipes.csv from the Kaggle archive into the data folder first.")

    csv.field_size_limit(10_000_000)
    kept = skipped = 0
    counts = {}

    print("Reading RAW_recipes.csv (this takes a minute)...")
    with open(RAW_FILE, newline="", encoding="utf-8") as fin, \
         open(CLEAN_FILE, "w", newline="", encoding="utf-8") as fout:
        reader = csv.DictReader(fin)
        writer = csv.writer(fout)
        writer.writerow(["id", "name", "type", "calories", "protein", "tags", "ingredients", "minutes"])

        for row in reader:
            tags = parse_list(row["tags"])
            meal_type = meal_type_from_tags(tags)
            nutrition = parse_list(row["nutrition"])
            name = clean_name(row["name"])
            if not meal_type or len(nutrition) < 5 or not name:
                skipped += 1
                continue
            # Desserts, drinks and sauces aren't meals, even if tagged as one
            if meal_type != "snack" and {"desserts", "beverages", "sauces", "condiments-etc"} & set(tags):
                skipped += 1
                continue

            calories = round(float(nutrition[0]))
            protein = round(float(nutrition[4]) * PROTEIN_DAILY_VALUE_G / 100)
            if not (MIN_CALORIES[meal_type] <= calories <= MAX_CALORIES[meal_type]) or protein > MAX_PROTEIN_G:
                skipped += 1
                continue

            ingredients = parse_list(row["ingredients"])
            diet = check_diet_tags([t for t in DIET_TAGS if t in tags], ingredients)
            try:
                minutes = int(row["minutes"])
            except ValueError:
                minutes = 0

            writer.writerow([row["id"], name, meal_type, calories, protein,
                             ";".join(diet), ";".join(ingredients), minutes])
            kept += 1
            counts[meal_type] = counts.get(meal_type, 0) + 1

    print(f"Done. Kept {kept:,} recipes, skipped {skipped:,}.")
    for t in ["breakfast", "lunch", "dinner", "snack"]:
        print(f"  {t:<10} {counts.get(t, 0):,}")
    print(f"Saved to {CLEAN_FILE}")


if __name__ == "__main__":
    main()
