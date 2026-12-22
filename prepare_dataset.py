#!/usr/bin/env python3
"""
Prepare the Food.com dataset for the meal planner (pandas + numpy version).

Reads data/RAW_recipes.csv (from Kaggle: "Food.com Recipes and User Interactions")
and writes data/recipes_clean.csv with one row per usable recipe:

    id, name, type, calories, protein, tags, ingredients, main_ingredients, kosher, minutes

Steps:
  1. Load the raw CSV with pandas
  2. Split the "nutrition" list column into numeric columns
  3. Work out each recipe's meal type from its Food.com tags
  4. Convert protein from % daily value to grams
  5. Drop non-meals (desserts, drinks, sauces) and calorie / protein outliers
  6. Check the vegetarian / vegan / gluten-free tags against the ingredients
  7. Feature engineering: tag each recipe's main ingredient groups
  8. Feature engineering: kosher category (meat / dairy / parve / not kosher)
  9. Save the cleaned file and print a summary, including an IQR outlier check

Requires pandas and numpy:  pip install pandas numpy
Run once:  python prepare_dataset.py
"""

import ast
import os
import re
import sys

import numpy as np
import pandas as pd

from ingredients import GROUP_PATTERNS
from kosher import kosher_category

HERE = os.path.dirname(os.path.abspath(__file__))
RAW_FILE = os.path.join(HERE, "data", "RAW_recipes.csv")
CLEAN_FILE = os.path.join(HERE, "data", "recipes_clean.csv")

MEAL_TYPES = ["breakfast", "lunch", "dinner", "snack"]
PROTEIN_DAILY_VALUE_G = 50
DIET_TAGS = ["vegetarian", "vegan", "gluten-free"]
NUTRITION_COLUMNS = ["calories", "total_fat_pdv", "sugar_pdv", "sodium_pdv",
                     "protein_pdv", "saturated_fat_pdv", "carbs_pdv"]

# Food.com tag -> our meal type. Checked in this order: the first match wins.
TYPE_TAGS = [
    ("breakfast", "breakfast"),
    ("brunch", "breakfast"),
    ("lunch", "lunch"),
    ("snacks", "snack"),
    ("main-dish", "dinner"),
]
NON_MEAL_TAGS = ["desserts", "beverages", "sauces", "condiments-etc"]

# Calorie limits per serving for each meal type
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
                    "cream of tartar", "non-dairy", "dairy-free", "egg replacer",
                    "butternut", "butter bean", "honeydew"]
GLUTEN_WORDS = ["flour", "wheat", "bread", "pasta", "noodle", "spaghetti", "macaroni",
                "barley", "rye", "couscous", "tortilla", "cracker", "breadcrumb", "pita",
                "bun", "biscuit", "soy sauce", "beer", "bulgur", "semolina", "seitan"]
GLUTEN_EXCEPTIONS = ["gluten-free", "gluten free", "rice flour", "almond flour", "coconut flour",
                     "corn tortilla", "rice noodle", "buckwheat", "tamari", "cornflour",
                     "chickpea flour", "potato flour", "tapioca flour", "rice pasta"]


def word_pattern(words):
    """Regex matching a word that starts with any of `words`
    (so 'cod' matches 'cod fillet' but not 'avocado')."""
    return re.compile(r"\b(" + "|".join(map(re.escape, words)) + ")")


MEAT_RE = word_pattern(MEAT_FISH_WORDS)
ANIMAL_RE = word_pattern(ANIMAL_PRODUCT_WORDS)
GLUTEN_RE = word_pattern(GLUTEN_WORDS)


def has_word(ingredients, pattern, exceptions):
    for ing in ingredients:
        ing = ing.lower()
        if any(e in ing for e in exceptions):
            continue
        if pattern.search(ing):
            return True
    return False


def check_diet_tags(row):
    """Keep only the diet tags that the ingredient list supports."""
    diet = [t for t in DIET_TAGS if row[t]]
    if not diet:
        return ""
    ingredients = row["ingredients_list"]
    if "vegan" in diet and "vegetarian" not in diet:
        diet.insert(0, "vegetarian")   # every vegan meal is also vegetarian
    if has_word(ingredients, MEAT_RE, MEAT_EXCEPTIONS):
        diet = [d for d in diet if d not in ("vegetarian", "vegan")]
    if "vegan" in diet and has_word(ingredients, ANIMAL_RE, VEGAN_EXCEPTIONS):
        diet.remove("vegan")
    if "gluten-free" in diet and has_word(ingredients, GLUTEN_RE, GLUTEN_EXCEPTIONS):
        diet.remove("gluten-free")
    return ";".join(diet)


def has_tag(tags, tag):
    """True where the raw tags text contains this exact tag, e.g. 'vegan'."""
    return tags.str.contains(f"'{tag}'", regex=False)


def iqr_outliers(values):
    """Upper fence and number of values above it, using the 1.5 x IQR rule."""
    q1, q3 = np.percentile(values, [25, 75])
    fence = q3 + 1.5 * (q3 - q1)
    return fence, int((values > fence).sum())


def main():
    if not os.path.exists(RAW_FILE):
        sys.exit(f"Can't find {RAW_FILE}.\n"
                 "Unzip RAW_recipes.csv from the Kaggle archive into the data folder first.")

    # ---- 1. Load ----
    print("Reading RAW_recipes.csv...")
    df = pd.read_csv(RAW_FILE, usecols=["name", "id", "minutes", "tags", "nutrition", "ingredients"])
    total = len(df)
    print(f"  {total:,} recipes loaded")

    # ---- 2. Split the nutrition list "[cal, fat, sugar, ...]" into columns ----
    nutrition = df["nutrition"].str.strip("[]").str.split(",", expand=True).astype(float)
    nutrition.columns = NUTRITION_COLUMNS
    df = pd.concat([df, nutrition], axis=1)

    # ---- 3. Meal type from tags (first matching tag wins) ----
    df["tags"] = df["tags"].fillna("")
    conditions = [has_tag(df["tags"], tag) for tag, _ in TYPE_TAGS]
    choices = [meal_type for _, meal_type in TYPE_TAGS]
    df["type"] = np.select(conditions, choices, default="")

    # ---- 4. Clean names, convert protein to grams, round calories ----
    df["name"] = (df["name"].fillna("")
                  .str.replace(r"\s+", " ", regex=True).str.strip().str.title())
    df["calories"] = np.round(df["calories"]).astype(int)
    df["protein"] = np.round(df["protein_pdv"] * PROTEIN_DAILY_VALUE_G / 100).astype(int)
    df["minutes"] = pd.to_numeric(df["minutes"], errors="coerce").fillna(0).astype(int)

    # ---- 5. Filter: real meals with sensible nutrition values ----
    is_meal = (df["type"] != "") & (df["name"] != "")
    is_non_meal = np.logical_or.reduce([has_tag(df["tags"], t) for t in NON_MEAL_TAGS])
    is_non_meal &= df["type"] != "snack"          # e.g. a dessert tagged as a snack is fine
    min_cal = df["type"].map(MIN_CALORIES)
    max_cal = df["type"].map(MAX_CALORIES)
    in_range = df["calories"].between(min_cal, max_cal) & (df["protein"] <= MAX_PROTEIN_G)

    df = df[is_meal & ~is_non_meal & in_range].copy()

    # ---- 6. Check diet tags against ingredients ----
    for tag in DIET_TAGS:
        df[tag] = has_tag(df["tags"], tag)
    df["ingredients_list"] = df["ingredients"].apply(ast.literal_eval)
    df["tags"] = df.apply(check_diet_tags, axis=1)
    df["ingredients"] = df["ingredients_list"].str.join(";")

    # ---- 7. Feature: main ingredient groups (chicken, rice, nuts...) ----
    # One True/False column per group, then combined into "Chicken;Rice"
    text = df["ingredients_list"].str.join(" | ").str.lower()
    groups = pd.DataFrame(index=df.index)
    for group, (keywords, exceptions) in GROUP_PATTERNS.items():
        checked = text.str.replace(exceptions, " ", regex=True) if exceptions else text
        groups[group] = checked.str.contains(keywords)
    df["main_ingredients"] = groups.dot(pd.Index(groups.columns) + ";").str.rstrip(";")

    # ---- 8. Feature: kosher category (meat / dairy / parve / not kosher) ----
    df["kosher"] = df["ingredients_list"].map(lambda ing: kosher_category(ing)[0])

    # ---- 9. Save and summarise ----
    clean = df[["id", "name", "type", "calories", "protein", "tags", "ingredients",
                "main_ingredients", "kosher", "minutes"]]
    clean.to_csv(CLEAN_FILE, index=False)

    print(f"\nDone. Kept {len(clean):,} recipes, skipped {total - len(clean):,}.")
    summary = clean.groupby("type").agg(
        recipes=("calories", "size"),
        median_kcal=("calories", "median"),
        max_kcal=("calories", "max"),
        median_protein_g=("protein", "median"),
    ).reindex(MEAL_TYPES)
    print(summary.to_string())

    print("\nRemaining high-calorie outliers (1.5 x IQR rule):")
    for meal_type in MEAL_TYPES:
        values = clean.loc[clean["type"] == meal_type, "calories"].to_numpy()
        fence, count = iqr_outliers(values)
        print(f"  {meal_type:<10} above {fence:,.0f} kcal: {count:,}")

    diet_counts = {t: int(clean["tags"].str.contains(t, regex=False).sum()) for t in DIET_TAGS}
    print(f"\nDiet tags: {diet_counts}")

    print("\nKosher categories:")
    print(clean["kosher"].value_counts().to_string())

    print("\nMost common main ingredients:")
    share = groups.loc[clean.index].mean().sort_values(ascending=False)
    for group, pct in share.items():
        print(f"  {group:<16} {pct:6.1%}")
    print(f"Saved to {CLEAN_FILE}")


if __name__ == "__main__":
    main()
