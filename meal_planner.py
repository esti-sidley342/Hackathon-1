#!/usr/bin/env python3
"""
Meal Idea Generator with Calorie Limits
---------------------------------------
A simple command-line app that suggests meals that fit a calorie limit
and builds full-day meal plans that stay under a daily calorie target.

Features:
  1. Find meal ideas under a calorie limit (filter by meal type and diet)
  2. Build a random full-day plan (breakfast, lunch, dinner + snacks)
  3. Add your own meals (saved to my_meals.json next to this script)
  4. List every meal in the database

Meals come from a small built-in list, plus ~98,000 Food.com recipes
if data/recipes_clean.csv exists (create it with prepare_dataset.py).

No external packages needed - just run:  python meal_planner.py
Calorie numbers are per serving and approximate.
"""

import csv
import json
import os
import random
import textwrap
from datetime import date, timedelta

from collections import Counter
from functools import reduce

from ingredients import DIET_EXCLUDED_GROUPS, INGREDIENT_GROUPS, find_main_ingredients
from models import Meal
from kosher import KOSHER_CATEGORIES, KOSHER_DISCLAIMER, MEAT_SWAP, dairy_swaps, kosher_category
from preferences import FoodPreferences
from ratings import RATING_SCALE, MealRatings
from patterns import Patterns
from recommender import COOLDOWN_WEEKS, Recommender
from shopping_list import ShoppingList
from summary import generate_week_summary
from tracking import FoodHistory, WeightLog
from weekly_plan import DAYS, EveryDayDifferent, SomeRepeats, WeeklyPlanner
from exercise import EXERCISE_TYPES, LIFESTYLES, Exercise, ExerciseRoutine
from calorie_calculator import (
    ACTIVITY_LEVELS, GOAL_LABELS, GOAL_PACES,
    calculate_goal_target, estimate_maintenance, estimate_maintenance_with_routine,
    goal_allowed, meal_limits,
)

# ----------------------------------------------------------------------
# Built-in meal database
# Each meal: name, type, calories, protein (g), tags, ingredients
# ----------------------------------------------------------------------
MEALS = [
    # ---------------- Breakfast ----------------
    {"name": "Greek yogurt with berries and honey", "type": "breakfast", "calories": 250, "protein": 18,
     "tags": ["vegetarian", "gluten-free"], "ingredients": ["Greek yogurt", "mixed berries", "honey"]},
    {"name": "Oatmeal with banana and peanut butter", "type": "breakfast", "calories": 380, "protein": 12,
     "tags": ["vegetarian", "vegan"], "ingredients": ["rolled oats", "banana", "peanut butter", "plant milk"]},
    {"name": "Veggie omelette (2 eggs)", "type": "breakfast", "calories": 280, "protein": 18,
     "tags": ["vegetarian", "gluten-free"], "ingredients": ["eggs", "spinach", "peppers", "onion", "feta"]},
    {"name": "Avocado toast with poached egg", "type": "breakfast", "calories": 340, "protein": 14,
     "tags": ["vegetarian"], "ingredients": ["whole-grain bread", "avocado", "egg", "chili flakes"]},
    {"name": "Shakshuka with pita", "type": "breakfast", "calories": 420, "protein": 20,
     "tags": ["vegetarian"], "ingredients": ["eggs", "tomatoes", "peppers", "onion", "pita"]},
    {"name": "Cottage cheese with fruit", "type": "breakfast", "calories": 200, "protein": 22,
     "tags": ["vegetarian", "gluten-free"], "ingredients": ["cottage cheese", "pineapple", "cinnamon"]},
    {"name": "Smoothie bowl", "type": "breakfast", "calories": 310, "protein": 9,
     "tags": ["vegetarian", "vegan", "gluten-free"], "ingredients": ["frozen berries", "banana", "plant milk", "granola"]},
    {"name": "Whole-wheat pancakes with fruit", "type": "breakfast", "calories": 450, "protein": 13,
     "tags": ["vegetarian"], "ingredients": ["whole-wheat flour", "egg", "milk", "strawberries"]},
    {"name": "Tofu scramble with toast", "type": "breakfast", "calories": 330, "protein": 21,
     "tags": ["vegetarian", "vegan"], "ingredients": ["firm tofu", "turmeric", "spinach", "toast"]},
    {"name": "Chia pudding", "type": "breakfast", "calories": 260, "protein": 8,
     "tags": ["vegetarian", "vegan", "gluten-free"], "ingredients": ["chia seeds", "coconut milk", "mango"]},

    # ---------------- Lunch ----------------
    {"name": "Grilled chicken salad", "type": "lunch", "calories": 380, "protein": 35,
     "tags": ["gluten-free"], "ingredients": ["chicken breast", "mixed greens", "cucumber", "tomato", "olive oil"]},
    {"name": "Lentil soup with bread", "type": "lunch", "calories": 420, "protein": 22,
     "tags": ["vegetarian", "vegan"], "ingredients": ["red lentils", "carrot", "onion", "cumin", "bread"]},
    {"name": "Turkey and hummus wrap", "type": "lunch", "calories": 450, "protein": 30,
     "tags": [], "ingredients": ["tortilla", "turkey slices", "hummus", "lettuce", "tomato"]},
    {"name": "Quinoa Buddha bowl", "type": "lunch", "calories": 520, "protein": 18,
     "tags": ["vegetarian", "vegan", "gluten-free"], "ingredients": ["quinoa", "chickpeas", "sweet potato", "kale", "tahini"]},
    {"name": "Tuna salad on greens", "type": "lunch", "calories": 340, "protein": 32,
     "tags": ["gluten-free"], "ingredients": ["tuna", "greens", "olives", "red onion", "lemon"]},
    {"name": "Falafel pita with salad", "type": "lunch", "calories": 560, "protein": 19,
     "tags": ["vegetarian", "vegan"], "ingredients": ["falafel", "pita", "tahini", "cabbage", "pickles"]},
    {"name": "Caprese sandwich", "type": "lunch", "calories": 480, "protein": 20,
     "tags": ["vegetarian"], "ingredients": ["ciabatta", "mozzarella", "tomato", "basil", "pesto"]},
    {"name": "Chicken burrito bowl", "type": "lunch", "calories": 600, "protein": 40,
     "tags": ["gluten-free"], "ingredients": ["chicken", "rice", "black beans", "salsa", "corn"]},
    {"name": "Vegetable miso soup with tofu", "type": "lunch", "calories": 220, "protein": 14,
     "tags": ["vegetarian", "vegan"], "ingredients": ["miso", "tofu", "seaweed", "mushrooms", "green onion"]},
    {"name": "Egg salad lettuce wraps", "type": "lunch", "calories": 300, "protein": 18,
     "tags": ["vegetarian", "gluten-free"], "ingredients": ["eggs", "Greek yogurt", "mustard", "lettuce"]},

    # ---------------- Dinner ----------------
    {"name": "Baked salmon with roasted vegetables", "type": "dinner", "calories": 520, "protein": 38,
     "tags": ["gluten-free"], "ingredients": ["salmon", "broccoli", "carrots", "olive oil", "lemon"]},
    {"name": "Chicken stir-fry with brown rice", "type": "dinner", "calories": 580, "protein": 40,
     "tags": [], "ingredients": ["chicken", "bell peppers", "snap peas", "soy sauce", "brown rice"]},
    {"name": "Vegetable curry with rice", "type": "dinner", "calories": 550, "protein": 14,
     "tags": ["vegetarian", "vegan", "gluten-free"], "ingredients": ["chickpeas", "cauliflower", "coconut milk", "curry paste", "rice"]},
    {"name": "Turkey meatballs with zucchini noodles", "type": "dinner", "calories": 430, "protein": 36,
     "tags": ["gluten-free"], "ingredients": ["ground turkey", "zucchini", "tomato sauce", "parmesan"]},
    {"name": "Whole-wheat spaghetti bolognese", "type": "dinner", "calories": 650, "protein": 35,
     "tags": [], "ingredients": ["whole-wheat pasta", "lean beef", "tomato", "onion", "garlic"]},
    {"name": "Black bean tacos", "type": "dinner", "calories": 480, "protein": 17,
     "tags": ["vegetarian", "vegan", "gluten-free"], "ingredients": ["corn tortillas", "black beans", "avocado", "salsa", "cabbage"]},
    {"name": "Grilled steak with sweet potato", "type": "dinner", "calories": 620, "protein": 45,
     "tags": ["gluten-free"], "ingredients": ["sirloin steak", "sweet potato", "green beans"]},
    {"name": "Shrimp and vegetable skewers", "type": "dinner", "calories": 360, "protein": 32,
     "tags": ["gluten-free"], "ingredients": ["shrimp", "zucchini", "onion", "peppers", "garlic"]},
    {"name": "Stuffed bell peppers", "type": "dinner", "calories": 450, "protein": 24,
     "tags": ["gluten-free"], "ingredients": ["bell peppers", "ground beef", "rice", "tomato", "cheese"]},
    {"name": "Mushroom risotto", "type": "dinner", "calories": 540, "protein": 15,
     "tags": ["vegetarian", "gluten-free"], "ingredients": ["arborio rice", "mushrooms", "parmesan", "stock", "onion"]},
    {"name": "Baked cod with quinoa", "type": "dinner", "calories": 410, "protein": 36,
     "tags": ["gluten-free"], "ingredients": ["cod", "quinoa", "cherry tomatoes", "spinach"]},
    {"name": "Tofu and veggie noodle bowl", "type": "dinner", "calories": 500, "protein": 22,
     "tags": ["vegetarian", "vegan"], "ingredients": ["rice noodles", "tofu", "bok choy", "soy sauce", "sesame"]},

    # ---------------- Snacks ----------------
    {"name": "Apple with almond butter", "type": "snack", "calories": 190, "protein": 4,
     "tags": ["vegetarian", "vegan", "gluten-free"], "ingredients": ["apple", "almond butter"]},
    {"name": "Hummus and carrot sticks", "type": "snack", "calories": 150, "protein": 5,
     "tags": ["vegetarian", "vegan", "gluten-free"], "ingredients": ["hummus", "carrots"]},
    {"name": "Handful of mixed nuts", "type": "snack", "calories": 170, "protein": 5,
     "tags": ["vegetarian", "vegan", "gluten-free"], "ingredients": ["almonds", "walnuts", "cashews"]},
    {"name": "Hard-boiled eggs (2)", "type": "snack", "calories": 140, "protein": 12,
     "tags": ["vegetarian", "gluten-free"], "ingredients": ["eggs"]},
    {"name": "Rice cakes with cottage cheese", "type": "snack", "calories": 130, "protein": 10,
     "tags": ["vegetarian", "gluten-free"], "ingredients": ["rice cakes", "cottage cheese", "cucumber"]},
    {"name": "Banana", "type": "snack", "calories": 105, "protein": 1,
     "tags": ["vegetarian", "vegan", "gluten-free"], "ingredients": ["banana"]},
    {"name": "Edamame", "type": "snack", "calories": 120, "protein": 11,
     "tags": ["vegetarian", "vegan", "gluten-free"], "ingredients": ["edamame", "sea salt"]},
    {"name": "Protein yogurt cup", "type": "snack", "calories": 110, "protein": 15,
     "tags": ["vegetarian", "gluten-free"], "ingredients": ["high-protein yogurt"]},
    {"name": "Dark chocolate and strawberries", "type": "snack", "calories": 160, "protein": 2,
     "tags": ["vegetarian", "vegan", "gluten-free"], "ingredients": ["dark chocolate", "strawberries"]},
]
MEALS = [Meal.create(m) for m in MEALS]

MEAL_TYPES = ["breakfast", "lunch", "dinner", "snack"]
DIETS = ["any", "vegetarian", "vegan", "gluten-free", "kosher"]
HERE = os.path.dirname(os.path.abspath(__file__))
CUSTOM_FILE = os.path.join(HERE, "my_meals.json")
DATASET_FILE = os.path.join(HERE, "data", "recipes_clean.csv")
PROFILE_FILE = os.path.join(HERE, "my_profile.json")
WEEK_FILE = os.path.join(HERE, "my_weekly_plan.txt")
WEIGHT_FILE = os.path.join(HERE, "my_weight_log.json")
HISTORY_FILE = os.path.join(HERE, "my_food_history.json")
RATINGS_FILE = os.path.join(HERE, "my_ratings.json")
CHARTS_DIR = os.path.join(HERE, "charts")
PAGE_SIZE = 15          # how many results to show at a time
_dataset_cache = None



# ----------------------------------------------------------------------
# Loading the Food.com dataset (made by prepare_dataset.py)
# ----------------------------------------------------------------------
def load_dataset():
    """Load data/recipes_clean.csv once. Returns [] if it hasn't been prepared."""
    global _dataset_cache
    if _dataset_cache is not None:
        return _dataset_cache
    _dataset_cache = []
    if not os.path.exists(DATASET_FILE):
        return _dataset_cache
    with open(DATASET_FILE, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            _dataset_cache.append(Meal.create({
                "id": int(row["id"]),
                "name": row["name"],
                "type": row["type"],
                "calories": int(row["calories"]),
                "protein": int(row["protein"]),
                "tags": [t for t in row["tags"].split(";") if t],
                "ingredients": [i for i in row["ingredients"].split(";") if i],
                "main_ingredients": [g for g in row.get("main_ingredients", "").split(";") if g],
                "kosher": row.get("kosher") or kosher_category(row["ingredients"].split(";"))[0],
                "minutes": int(row["minutes"] or 0),
            }))
    return _dataset_cache


# ----------------------------------------------------------------------
# Saving / loading custom meals
# ----------------------------------------------------------------------
def load_custom_meals():
    if not os.path.exists(CUSTOM_FILE):
        return []
    try:
        with open(CUSTOM_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        print("  (Could not read my_meals.json - starting with no custom meals.)")
        return []


def save_custom_meals(custom):
    with open(CUSTOM_FILE, "w", encoding="utf-8") as f:
        json.dump(custom, f, indent=2)


def all_meals():
    meals = MEALS + load_dataset() + [Meal.create(m) for m in load_custom_meals()]
    for m in meals:   # built-in and custom meals don't have this column yet
        if "main_ingredients" not in m:
            m["main_ingredients"] = find_main_ingredients(m.get("ingredients", []))
        if "kosher" not in m:
            m["kosher"] = kosher_category(m.get("ingredients", []))[0]
    return meals


def load_profile():
    if not os.path.exists(PROFILE_FILE):
        return None
    try:
        with open(PROFILE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return None


def save_profile(profile):
    with open(PROFILE_FILE, "w", encoding="utf-8") as f:
        json.dump(profile, f, indent=2)


def update_profile(**changes):
    """Change some profile fields and keep the rest (e.g. keep food
    preferences when the calorie target is recalculated)."""
    profile = load_profile() or {}
    profile.update(changes)
    save_profile(profile)


def load_preferences():
    return FoodPreferences.from_dict((load_profile() or {}).get("preferences"))


_patterns_cache = []


def load_patterns():
    """Patterns learned from Food.com users (prepare_patterns.py), loaded once; None if missing."""
    if not _patterns_cache:
        _patterns_cache.append(Patterns.load(os.path.join(HERE, "data")))
    return _patterns_cache[0]


def load_recommender(cooldowns=True):
    """Food preferences + meal ratings + food history + Food.com patterns,
    for choosing what to suggest."""
    return Recommender(load_preferences(), MealRatings(RATINGS_FILE), FoodHistory(HISTORY_FILE),
                       cooldowns=cooldowns, patterns=load_patterns())


def meals_to_rate(history, ratings, today=None):
    """Recipes eaten (date up to today) in the last 7 days, plus any older eaten
    ones never rated - most recent first, with how many times each was eaten."""
    today = today or date.today()
    week_start = today - timedelta(days=6)
    found = {}
    for e in history.entries:
        eaten_on = date.fromisoformat(e["date"])
        if eaten_on > today:
            continue                                   # planned, not eaten yet
        if eaten_on >= week_start or ratings.stars(e["name"]) is None:
            item = found.setdefault(e["name"], {"meal": e, "times": 0, "last": eaten_on})
            item["times"] += 1
            item["last"] = max(item["last"], eaten_on)
    return sorted(found.values(), key=lambda i: i["last"], reverse=True)


def unrated_count():
    ratings = MealRatings(RATINGS_FILE)
    return sum(1 for i in meals_to_rate(FoodHistory(HISTORY_FILE), ratings)
               if ratings.stars(i["meal"]["name"]) is None)

# ----------------------------------------------------------------------
# Core logic
# ----------------------------------------------------------------------
def filter_meals(meals, max_calories=None, meal_type=None, diet="any", min_protein=0, keyword="",
                 preferences=None):
    """Return meals matching every given filter, sorted by calories.
    keyword matches the meal name or any ingredient (case-insensitive).
    preferences (a FoodPreferences) removes meals with foods to avoid."""
    keyword = keyword.strip().lower()
    result = []
    for m in meals:
        if keyword and keyword not in m["name"].lower() and \
                not any(keyword in i.lower() for i in m.get("ingredients", [])):
            continue
        if max_calories is not None and m["calories"] > max_calories:
            continue
        if meal_type and m["type"] != meal_type:
            continue
        if diet == "kosher":
            if m.get("kosher") not in KOSHER_CATEGORIES:
                continue
        elif diet != "any" and (diet not in m["tags"]
                                or DIET_EXCLUDED_GROUPS.get(diet, set()) & set(m.get("main_ingredients", []))):
            continue
        if m.get("protein", 0) < min_protein:
            continue
        result.append(m)
    if preferences is not None:
        result = preferences.filter_meals(result)
    return sorted(result, key=lambda m: m["calories"])


def build_day_plan(daily_target, diet="any", attempts=3000, preferences=None):
    """
    Randomly combine breakfast + lunch + dinner (+ up to 2 snacks) and keep
    the combination that gets closest to the daily target without going over.
    With preferences, avoided foods are left out and favourites are picked
    FoodPreferences.FAVOURITE_WEIGHT times more often.
    """
    preferences = preferences or FoodPreferences()
    meals = all_meals()
    pools = {t: filter_meals(meals, meal_type=t, diet=diet, preferences=preferences)
             for t in MEAL_TYPES}

    for t in ["breakfast", "lunch", "dinner"]:
        if not pools[t]:
            return None, f"No {t} options match your diet and foods to avoid."

    # Cumulative weights, worked out once per pool, make weighted picks fast
    cum_weights = {}
    for t, pool in pools.items():
        weights = list(map(preferences.weight, pool))
        cum_weights[t] = [sum(weights[:1])] if weights else []
        for w in weights[1:]:
            cum_weights[t].append(cum_weights[t][-1] + w)

    def pick(t, k=1):
        return random.choices(pools[t], cum_weights=cum_weights[t], k=k)

    best_plan, best_total = None, -1
    for _ in range(attempts):
        plan = [pick(t)[0] for t in ["breakfast", "lunch", "dinner"]]
        n_snacks = random.randint(0, 2) if pools["snack"] else 0
        snacks = pick("snack", n_snacks) if n_snacks else []
        if len(snacks) == 2 and snacks[0] is snacks[1]:
            snacks = snacks[:1]                       # no duplicate snack
        plan += snacks
        total = reduce(lambda acc, m: acc + m["calories"], plan, 0)
        if best_total < total <= daily_target:
            best_plan, best_total = plan, total
            if daily_target - total <= 25:   # close enough - stop early
                break

    if best_plan is None:
        cheapest = sum(pools[t][0]["calories"] for t in ["breakfast", "lunch", "dinner"])
        return None, (f"Can't fit 3 meals under {daily_target} kcal "
                      f"(the lowest possible is about {cheapest} kcal).")
    return best_plan, None


# ----------------------------------------------------------------------
# Display helpers
# ----------------------------------------------------------------------
def show_meal(m, index=None, details=True, preferences=None, kosher=False):
    prefix = f"{index:>2}. " if index is not None else "  - "
    tag_list = m["tags"] + ([f"kosher - {m['kosher']}"] if kosher else [])
    tags = f" [{', '.join(tag_list)}]" if tag_list else ""
    minutes = f", {m['minutes']} min" if m.get("minutes") else ""
    print(f"{prefix}{m['name']}  -  {m['calories']} kcal, {m.get('protein', 0)} g protein{minutes}{tags}")
    if kosher and m.get("kosher") == MEAT_SWAP:
        swaps = "; ".join(f"{a} -> {b}" for a, b in dairy_swaps(m.get("ingredients", [])))
        print(f"      Kosher swaps: {swaps}")
    favourites = preferences.favourite_matches(m) if preferences else []
    if favourites:
        print(f"      * Has your favourites: {', '.join(favourites)}")
    if details and m.get("ingredients"):
        ingredients = m["ingredients"]
        shown = ", ".join(ingredients[:8]) + (f" (+{len(ingredients) - 8} more)" if len(ingredients) > 8 else "")
        print(f"      Ingredients: {shown}")


def show_plan(plan, target, preferences=None, kosher=False):
    print("\n=========== Your meal plan ===========")
    order = {t: i for i, t in enumerate(MEAL_TYPES)}
    for m in sorted(plan, key=lambda m: order[m["type"]]):
        print(f"\n{m['type'].upper()}")
        show_meal(m, preferences=preferences, kosher=kosher)
    total = sum(m["calories"] for m in plan)
    protein = sum(m.get("protein", 0) for m in plan)
    print("\n--------------------------------------")
    print(f"Total: {total} kcal  |  {protein} g protein")
    print(f"Target: {target} kcal  |  Remaining: {target - total} kcal")
    print("======================================")


# ----------------------------------------------------------------------
# Input helpers
# ----------------------------------------------------------------------
def ask_int(prompt, minimum=0, allow_blank=False):
    while True:
        raw = input(prompt).strip()
        if allow_blank and raw == "":
            return None
        if raw.isdigit() and int(raw) >= minimum:
            return int(raw)
        print(f"  Please enter a whole number of at least {minimum}.")


def ask_number(prompt, minimum, maximum):
    """Ask for a number (decimals allowed) between minimum and maximum."""
    while True:
        raw = input(prompt).strip().replace(",", ".")
        try:
            value = float(raw)
        except ValueError:
            value = None
        if value is not None and minimum <= value <= maximum:
            return value
        print(f"  Please enter a number between {minimum} and {maximum}.")


def ask_choice(prompt, options, allow_blank=False):
    print(prompt)
    for i, opt in enumerate(options, 1):
        print(f"  {i}. {opt}")
    while True:
        raw = input("Choose a number" + (" (Enter to skip): " if allow_blank else ": ")).strip()
        if allow_blank and raw == "":
            return None
        if raw.isdigit() and 1 <= int(raw) <= len(options):
            return options[int(raw) - 1]
        print("  Invalid choice, try again.")


# ----------------------------------------------------------------------
# Menu actions
# ----------------------------------------------------------------------
def ask_exercise_routine(weight):
    """Day-to-day activity plus each type of exercise. Starts from the saved routine."""
    saved = ExerciseRoutine.from_dict((load_profile() or {}).get("routine"))
    if saved.exercises and input(f"\nYour saved exercise:\n" + "\n".join(
            f"  - {e.describe(weight)}" for e in saved.exercises)
            + "\nKeep it? (y/n): ").strip().lower() == "y":
        return saved

    lifestyle = ask_choice("\nOutside exercise, how active is your day?", [label for label, _ in LIFESTYLES])
    routine = ExerciseRoutine(lifestyle)
    print("\nNow your regular exercise - add each type you do (e.g. weight training, cardio).")
    while input("Add a type of exercise? (y/n): ").strip().lower() == "y":
        kind = ask_choice("Which exercise?", list(EXERCISE_TYPES))
        options = list(EXERCISE_TYPES[kind])
        intensity = options[0] if len(options) == 1 else ask_choice("How hard?", options)
        sessions = ask_int("How many times a week? ", minimum=1)
        minutes = ask_int("Minutes each time? ", minimum=5)
        try:
            exercise = Exercise(kind, intensity, min(sessions, Exercise.MAX_SESSIONS),
                                min(minutes, Exercise.MAX_MINUTES))
        except ValueError as error:
            print(f"  {error}")
            continue
        routine.add(exercise)
        print(f"  Added: {exercise.describe(weight)}")
    if routine.exercises:
        print(f"Your exercise burns about {routine.kcal_per_week(weight):,} kcal a week "
              f"({routine.kcal_per_day(weight)} a day on average).")
    return routine


def action_calorie_calculator():
    print("\nDaily calorie calculator")
    print("Estimates your daily calories with the Mifflin-St Jeor equation.")
    print("It's an estimate for healthy adults, not medical advice.\n")

    # ---- Step 1: personal details -> maintenance calories ----
    gender = ask_choice("Gender?", ["male", "female"])
    height = ask_number("Height in cm (e.g. 170): ", 120, 230)
    weight = ask_number("Current weight in kg (e.g. 70.5): ", 30, 300)
    age = int(ask_number("Age in years: ", 18, 100))
    routine = ask_exercise_routine(weight)

    base = estimate_maintenance_with_routine(gender, weight, height, age, routine)
    protein_low, protein_high = routine.protein_range_g(weight)
    print("\n------------------------------------------")
    print(f"Calories burned at rest (BMR):    {base['bmr']} kcal")
    print(f"Exercise, averaged over the week: {base['exercise']} kcal a day")
    print(f"Calories to keep your weight:     {base['maintenance']} kcal a day")
    print(f"BMI:                              {base['bmi']}")
    protein = f"{protein_low}" if protein_low == protein_high else f"{protein_low}-{protein_high}"
    print(f"Suggested protein:                {protein} g a day")
    print("------------------------------------------")

    # ---- Step 2: goal -> daily target within safety limits ----
    while True:
        goal_label = ask_choice("\nAre you trying to lose weight or bulk up?", list(GOAL_LABELS.values()))
        goal = next(k for k, v in GOAL_LABELS.items() if v == goal_label)
        allowed, message = goal_allowed(goal, base["bmi"])
        if allowed:
            break
        print("\n" + message)

    paces = GOAL_PACES[goal]
    if len(paces) == 1:
        pace_label, change = paces[0]
    else:
        pace_label = ask_choice("How fast?", [label for label, _ in paces])
        change = dict(paces)[pace_label]

    result = calculate_goal_target(gender, base["maintenance"], base["bmi"], goal, change)
    per_meal = meal_limits(result["target"])

    print("\n=========== Your daily target ===========")
    print(f"Goal:            {goal_label} - {pace_label}")
    print(f"Daily target:    {result['target']} kcal")
    sign = "+" if result["daily_change"] >= 0 else ""
    print(f"Versus keeping your weight: {sign}{result['daily_change']} kcal a day")
    if result["daily_change"]:
        direction = "gain" if result["weekly_change_kg"] > 0 else "loss"
        print(f"Expected {direction}: about {abs(result['weekly_change_kg'])} kg a week")
    print(f"Safe range for you: {result['minimum']} - {result['maximum']} kcal a day")
    for note in result["notes"]:
        print(f"  ! {note}")
    print("\nSuggested limit per meal:")
    for t in MEAL_TYPES:
        print(f"  {t.capitalize():<10} {per_meal[t]} kcal")
    print("=========================================")

    update_profile(gender=gender, height_cm=height, weight_kg=weight, age=age,
                   activity=routine.lifestyle, routine=routine.to_dict(),
                   exercise_kcal=base["exercise"], protein_g=[protein_low, protein_high], bmi=base["bmi"],
                   maintenance=base["maintenance"], goal=goal, pace=pace_label,
                   daily_limit=result["target"], safe_min=result["minimum"],
                   safe_max=result["maximum"], meal_limits=per_meal)
    print("\nSaved. Meal searches and day plans will now use these limits by default.")


def ask_numbers(prompt, maximum):
    """Ask for numbers like '1, 4 7' and return them as a list (blank = none)."""
    while True:
        raw = input(prompt).replace(",", " ").split()
        if all(x.isdigit() and 1 <= int(x) <= maximum for x in raw):
            return sorted(set(map(int, raw)))
        print(f"  Please enter numbers from 1 to {maximum}, separated by commas or spaces.")


def ingredient_group_counts():
    """How many recipes contain each main-ingredient group, most common first."""
    counts = Counter(g for m in all_meals() for g in m["main_ingredients"])
    return sorted(INGREDIENT_GROUPS, key=lambda g: -counts[g]), counts


def action_food_preferences():
    prefs = load_preferences()
    print("\nFoods you love, foods you like and foods to avoid")
    print("Foods you love are shown first in searches and picked much more often in plans;")
    print("foods you like are picked a little more often.")
    print("Foods to avoid are left out completely.")
    print("(This uses ingredient lists, so don't rely on it for serious allergies.)\n")
    if not prefs.is_empty:
        print("Currently:")
        print(prefs.describe())
        if input("\nStart again from scratch? (y/n): ").strip().lower() == "y":
            prefs.clear()

    groups, counts = ingredient_group_counts()
    print("\nMain ingredients (most common first):")
    for i, g in enumerate(groups, 1):
        print(f"  {i:>2}. {g:<17} ({counts[g]:,} recipes)")

    picked = ask_numbers("\nTick foods you LOVE - enter their numbers, e.g. 1, 5, 9 (Enter to skip): ",
                         len(groups))
    prefs.add_favourite_groups([groups[i - 1] for i in picked])
    picked = ask_numbers("Tick foods you LIKE - enter their numbers (Enter to skip): ", len(groups))
    prefs.add_like_groups([groups[i - 1] for i in picked])
    picked = ask_numbers("Tick foods to AVOID - enter their numbers (Enter to skip): ", len(groups))
    prefs.add_avoid_groups([groups[i - 1] for i in picked])

    prefs.add_favourite_words(input("\nAny other foods you love? Type them separated by commas,\n"
                                    "e.g. salmon, avocado, lemon (Enter to skip): "))
    prefs.add_avoid_words(input("Any other foods to avoid? e.g. cilantro, olives (Enter to skip): "))

    update_profile(preferences=prefs.to_dict())
    available = len(prefs.filter_meals(all_meals()))
    print("\nSaved.")
    print(prefs.describe())
    print(f"{available:,} meals don't contain anything you're avoiding.")


def action_find_meals():
    profile = load_profile()
    prefs = load_recommender(cooldowns=False)     # searching shows everything except 1/5 meals
    meal_type = ask_choice("\nMeal type?", MEAL_TYPES, allow_blank=True)
    if profile and "meal_limits" in profile:
        default = profile["meal_limits"][meal_type] if meal_type else profile["daily_limit"]
        limit = ask_int(f"Maximum calories per meal (Enter for your limit of {default}): ",
                        minimum=1, allow_blank=True) or default
    else:
        limit = ask_int("Maximum calories per meal: ", minimum=1)
    diet = ask_diet()
    min_protein = ask_int("Minimum protein in grams (Enter to skip): ", allow_blank=True) or 0
    keyword = input("Keyword or ingredient, e.g. chicken (Enter to skip): ")

    results = filter_meals(all_meals(), limit, meal_type, diet, min_protein, keyword, prefs)
    if not results:
        print("\nNo meals match those filters. Try a higher calorie limit or fewer filters.")
        return

    # With a big dataset there can be thousands of matches, so show a random
    # handful at a time - meals with your favourites first.
    random.shuffle(results)
    is_fav = {id(m): bool(prefs.favourite_matches(m)) for m in results}   # check each meal once
    results.sort(key=lambda m: not is_fav[id(m)])   # stable sort: keeps the shuffle
    n_fav = sum(is_fav.values())
    print(f"\nFound {len(results):,} meal idea(s)" +
          (f", {n_fav:,} with your favourites (shown first)." if n_fav else "."))
    start = 0
    while start < len(results):
        page = sorted(results[start:start + PAGE_SIZE], key=lambda m: m["calories"])
        print()
        for i, m in enumerate(page, start + 1):
            show_meal(m, i, preferences=prefs, kosher=diet == "kosher")
        start += PAGE_SIZE
        if diet == "kosher":
            show_kosher_disclaimer()
        if start >= len(results) or \
                input(f"\nShow {PAGE_SIZE} more? (y/n): ").strip().lower() != "y":
            break

    if input("\nPick one at random for me? (y/n): ").strip().lower() == "y":
        print("\nTry this:")
        show_meal(random.choices(results, weights=list(map(prefs.weight, results)))[0],
                  preferences=prefs, kosher=diet == "kosher")


def ask_diet():
    """Ask for a diet; choosing kosher shows the disclaimer straight away."""
    diet = ask_choice("Diet?", DIETS)
    if diet == "kosher":
        show_kosher_disclaimer()
    return diet


def show_kosher_disclaimer():
    print("\n" + textwrap.fill("PLEASE NOTE: " + KOSHER_DISCLAIMER, width=78))


def ask_daily_target():
    """Ask for a daily calorie target, defaulting to the user's saved limit and
    keeping it inside their safe range."""
    profile = load_profile()
    if profile and "daily_limit" in profile:
        target = ask_int(f"\nDaily calorie target (Enter for your limit of {profile['daily_limit']}): ",
                         minimum=500, allow_blank=True) or profile["daily_limit"]
        low, high = profile.get("safe_min"), profile.get("safe_max")
        if low and high and not (low <= target <= high):
            safe = min(max(target, low), high)
            print(f"  {target} kcal is outside your safe range of {low}-{high} kcal.")
            print(f"  Using {safe} kcal instead.")
            target = safe
        return target
    print("\nTip: use 'Calculate my daily calorie limit' to work out your target.")
    return ask_int("Daily calorie target (e.g. 1800): ", minimum=500)


def action_day_plan():
    prefs = load_recommender()
    target = ask_daily_target()
    diet = ask_diet()
    while True:
        plan, error = build_day_plan(target, diet, preferences=prefs)
        if error:
            print("\n" + error)
            return
        show_plan(plan, target, preferences=prefs, kosher=diet == "kosher")
        if diet == "kosher":
            show_kosher_disclaimer()
        if input("\nGenerate a different plan? (y/n): ").strip().lower() != "y":
            break
    if input("Save today's meals to your food history (for your charts)? (y/n): ").strip().lower() == "y":
        history = FoodHistory(HISTORY_FILE)
        history.add_meals(plan, "day plan")
        history.save()
        print(f"Saved. Your food history has {len(history)} meals.")


def ask_schedule():
    choice = ask_choice("\nHow much variety do you want?",
                        ["A different meal every day",
                         "Some repeats - cook once, eat leftovers the next day"])
    if choice.startswith("A different"):
        return EveryDayDifferent()
    print("\nHow many DIFFERENT recipes for each meal over the 7 days? (1-7)")
    counts = {}
    for t in ["breakfast", "lunch", "dinner"]:
        default = SomeRepeats.DEFAULTS[t]
        n = ask_int(f"  {t.capitalize()} (Enter for {default}): ", minimum=1, allow_blank=True) or default
        counts[t] = min(n, 7)
    return SomeRepeats(counts)


def ask_household_size():
    """How many people the week is cooked for (saved, so it's the default next time)."""
    saved = (load_profile() or {}).get("household_size", 1)
    n = ask_int(f"\nHow many people are you cooking for? (Enter for {saved}): ",
                minimum=1, allow_blank=True) or saved
    n = min(n, 20)
    if n != saved:
        update_profile(household_size=n)
    if n > 1:
        print(f"Calories in the plan are per person - the plan shows how many servings to cook for {n}.")
        print("Other people may need bigger or smaller portions than you.")
    return n


WHY_REJECTED = [
    ("Just not this week", None),
    ("Not for a while (rates it 2/5: not suggested for 8 weeks)", 2),
    ("Never suggest it again (rates it 1/5)", 1),
]


def review_week(planner, plan, prefs, diet):
    """Let the user check the week and swap meals before it's final.
    Returns "accept" or "new" (build a whole new week)."""
    options = ["Accept this week", "Swap a meal", "New snacks for a day",
               "Show the whole week again", "Build a whole new week"]
    while True:
        choice = ask_choice("\nReview your week - what would you like to do?", options)
        if choice == "Accept this week":
            return "accept"
        if choice == "Build a whole new week":
            return "new"
        if choice == "Show the whole week again":
            print("\n" + plan.to_text(prefs))
        elif choice == "Swap a meal":
            swap_meal(planner, plan, prefs, diet)
        else:
            day = DAYS.index(ask_choice("Which day?", DAYS))
            old = [s["name"] for s in plan.days[day]["snacks"]]
            planner.refit_snacks(plan, day, avoid=old)
            print("\n".join(plan.day_lines(day, prefs)))


def swap_meal(planner, plan, prefs, diet):
    day = DAYS.index(ask_choice("Which day?", DAYS))
    labels = {f"{t.capitalize()}: {plan.days[day][t]['name']} ({plan.days[day][t]['calories']} kcal)": t
              for t in ["breakfast", "lunch", "dinner"]}
    meal_type = labels[ask_choice("Which meal?", list(labels))]
    current = plan.days[day][meal_type]

    shared = plan.days_with(meal_type, current)
    if len(shared) > 1:
        print(f"\n{current['name']} is on {', '.join(DAYS[i] for i in shared)} (leftovers) - "
              "swapping it changes all of these days.")

    seen = set()
    while True:
        alternatives = planner.alternatives(plan, day, meal_type, n=5, exclude=seen)
        if not alternatives:
            print(f"\nNo other {meal_type}s fit this day's calories, your diet and foods to avoid.")
            return
        print(f"\nInstead of {current['name']} ({current['calories']} kcal):")
        for i, m in enumerate(alternatives, 1):
            why = prefs.reason(m)
            kosher = f" [kosher - {m.get('kosher')}]" if diet == "kosher" else ""
            print(f"  {i}. {m['name']}  -  {m['calories']} kcal, {m.get('protein', 0)} g protein{kosher}")
            if why:
                print(f"       {why}")
        raw = input("Pick a number, m for more options, or Enter to keep it: ").strip().lower()
        if raw == "":
            return
        if raw == "m":
            seen |= {m["name"] for m in alternatives}
            continue
        if raw.isdigit() and 1 <= int(raw) <= len(alternatives):
            new = alternatives[int(raw) - 1]
            break
        print("  Please enter one of the numbers, m, or press Enter.")

    reason = ask_choice(f"Why don't you want {current['name']}? (Enter = just not this week)",
                        [label for label, _ in WHY_REJECTED], allow_blank=True)
    stars = dict(WHY_REJECTED).get(reason)
    if stars and prefs.ratings is not None:
        prefs.ratings.rate(current, stars)
        prefs.ratings.save()
        print(f"  Noted - rated {stars}/5.")
    planner.exclude_recipe(current["name"])          # not offered again while planning this week

    changed = planner.swap(plan, day, meal_type, new)
    print(f"\nSwapped in {new['name']}. Updated:")
    for i in changed:
        print("\n".join(plan.day_lines(i, prefs)))


def action_weekly_plan():
    pending = unrated_count()
    if pending and input(f"\nYou have {pending} meal(s) you've eaten but not rated yet. Rate them now,\n"
                         "so your new plan can learn from them? (y/n): ").strip().lower() == "y":
        action_rate_meals()
    prefs = load_recommender()
    target = ask_daily_target()
    diet = ask_diet()
    schedule = ask_schedule()
    people = ask_household_size()

    meals = all_meals()
    pools = {t: filter_meals(meals, meal_type=t, diet=diet, preferences=prefs) for t in MEAL_TYPES}
    print("\nPlanning your week...")
    try:
        planner = WeeklyPlanner(pools, target, schedule, prefs, kosher=diet == "kosher")
    except ValueError as error:
        print(f"\n{error}")
        return
    while True:
        try:
            plan = planner.build()
        except ValueError as error:
            print(f"\n{error}")
            return
        plan.people = people
        print("\n" + plan.to_text(prefs))
        print("\n" + textwrap.fill("YOUR WEEK: " + generate_week_summary(plan, prefs, load_profile()),
                                   width=78))
        if review_week(planner, plan, prefs, diet) == "accept":
            break
        print("\nPlanning a new week...")

    week_note = generate_week_summary(plan, prefs, load_profile())
    if getattr(plan, "edited", False):               # show the week again with the swaps in
        print("\nYour final week:")
        print(plan.to_text(prefs))
        print("\n" + textwrap.fill("YOUR WEEK: " + week_note, width=78))

    shopping = ShoppingList(plan)
    print("\n" + shopping.to_text())

    if input(f"\nSave the plan and shopping list to {os.path.basename(WEEK_FILE)}? (y/n): "
             ).strip().lower() == "y":
        with open(WEEK_FILE, "w", encoding="utf-8") as f:
            f.write(plan.to_text(prefs) + "\n\n" + textwrap.fill("YOUR WEEK: " + week_note, width=78)
                    + "\n\n\n" + shopping.to_text() + "\n")
        print(f"Saved to {WEEK_FILE}")

    if input("Add this week's meals to your food history (for your charts)? (y/n): "
             ).strip().lower() == "y":
        history = FoodHistory(HISTORY_FILE)
        start = date.today()
        for i, day in enumerate(plan.days):
            history.add_meals(plan.day_meals(day), "weekly plan", start + timedelta(days=i))
        history.save()
        print(f"Saved. Your food history has {len(history)} meals.")


def action_add_meal():
    print("\nAdd your own meal")
    name = input("Name: ").strip()
    if not name:
        print("  Name can't be empty.")
        return
    meal_type = ask_choice("Meal type?", MEAL_TYPES)
    calories = ask_int("Calories: ", minimum=1)
    protein = ask_int("Protein in grams (Enter to skip): ", allow_blank=True) or 0
    tags = []
    for tag in ["vegetarian", "vegan", "gluten-free"]:
        if input(f"Is it {tag}? (y/n): ").strip().lower() == "y":
            tags.append(tag)
    ingredients = [s.strip() for s in input("Ingredients (comma-separated): ").split(",") if s.strip()]

    custom = load_custom_meals()
    custom.append({"name": name, "type": meal_type, "calories": calories, "protein": protein,
                   "tags": tags, "ingredients": ingredients})
    save_custom_meals(custom)
    print(f"\nSaved '{name}' to my_meals.json.")


def action_list_all():
    meals = all_meals()
    big = len(meals) > 200
    for t in MEAL_TYPES:
        group = filter_meals(meals, meal_type=t)
        print(f"\n{t.upper()} ({len(group):,})")
        if big:   # too many to print - show a random sample
            group = sorted(random.sample(group, min(10, len(group))), key=lambda m: m["calories"])
            print("  (random sample of 10)")
        for m in group:
            show_meal(m, details=False)


def action_rate_meals():
    history, ratings = FoodHistory(HISTORY_FILE), MealRatings(RATINGS_FILE)
    to_rate = meals_to_rate(history, ratings)
    if not to_rate:
        print("\nNothing to rate yet. Save a day or weekly plan to your food history,")
        print("and once you've eaten the meals you can rate them here.")
        return

    print("\nRate this week's meals - the app uses your ratings to plan future weeks:")
    for stars, meaning in RATING_SCALE.items():
        print(f"  {stars} = {meaning}")
    print("(Press Enter to skip a meal, or type q to stop.)\n")

    rated = 0
    for item in to_rate:
        meal = item["meal"]
        current = ratings.stars(meal["name"])
        times = f"eaten {item['times']}x" if item["times"] > 1 else "eaten once"
        now = f", you rated it {current}/5 before" if current else ""
        while True:
            raw = input(f"{meal['name']} ({times}{now}): ").strip().lower()
            if raw in ("", "q") or (raw.isdigit() and int(raw) in RATING_SCALE):
                break
            print("  Please enter 1-5, Enter to skip, or q to stop.")
        if raw == "q":
            break
        if raw:
            ratings.rate(meal, int(raw))
            rated += 1

    ratings.save()
    print(f"\nSaved {rated} rating(s). You've rated {len(ratings)} meals in total.")
    counts = ratings.count_by_stars()
    print(f"  Never again: {counts[1]}   Wait {COOLDOWN_WEEKS[2]} weeks: {counts[2]}   "
          f"Once a month: {counts[3]}   Regular: {counts[4]}   Every week: {counts[5]}")
    liked, disliked = Recommender(ratings=ratings).top_tastes()
    if liked:
        print(f"  You seem to like: {', '.join(liked)}")
    if disliked:
        print(f"  You seem less keen on: {', '.join(disliked)}")
    print("New suggestions will use this.")


def _import_charts():
    """matplotlib/seaborn load slowly and are only needed here, so import on demand."""
    try:
        import charts
        return charts
    except ImportError:
        print("\nCharts need matplotlib and seaborn. Install them with:")
        print("  pip install -r requirements.txt")
        return None


def ask_date(prompt):
    while True:
        raw = input(prompt).strip()
        if not raw:
            return date.today()
        try:
            day = date.fromisoformat(raw)
        except ValueError:
            print("  Please use the format YYYY-MM-DD, e.g. 2026-12-22.")
            continue
        if day > date.today():
            print("  That date is in the future.")
            continue
        return day


def action_log_weight():
    log = WeightLog(WEIGHT_FILE)
    previous = log.latest()
    if previous:
        print(f"\nLast entry: {previous['weight_kg']} kg on {previous['date']}")
    weight = ask_number("This week's weight in kg: ", WeightLog.MIN_KG, WeightLog.MAX_KG)
    day = ask_date("Date (YYYY-MM-DD, Enter for today): ")
    log.add(weight, day)
    log.save()
    print(f"Saved. {len(log)} weights logged, {log.change():+.1f} kg since your first entry.")

    profile = load_profile() or {}
    if profile.get("weight_kg") and abs(weight - profile["weight_kg"]) >= 2:
        print(f"Your calorie target was worked out at {profile['weight_kg']} kg. "
              "Consider recalculating it (main menu option 1).")


def action_weight_chart():
    log = WeightLog(WEIGHT_FILE)
    if len(log) == 0:
        print("\nNo weights logged yet - log one first.")
        return
    charts = _import_charts()
    if charts:
        path = os.path.join(CHARTS_DIR, "weight.png")
        print("\nOpening your weight chart (close the window to continue)...")
        profile = load_profile() or {}
        charts.weight_chart(log.entries, profile, path, unit=profile.get("units", {}).get("weight", "kg"))
        print(f"Saved to {path}")


def action_popular_foods_chart():
    history = FoodHistory(HISTORY_FILE)
    if len(history) == 0:
        print("\nYour food history is empty. After building a day or weekly plan,")
        print("answer 'y' when asked to save it to your food history.")
        return
    charts = _import_charts()
    if charts:
        path = os.path.join(CHARTS_DIR, "most_eaten_foods.png")
        print(f"\nOpening your most eaten foods, from {len(history)} meals "
              "(close the window to continue)...")
        charts.popular_foods_chart(history, path)
        print(f"Saved to {path}")


def action_charts():
    options = {
        "1": ("Log this week's weight", action_log_weight),
        "2": ("Show my weight chart", action_weight_chart),
        "3": ("Show my most eaten foods", action_popular_foods_chart),
        "4": ("Back to the main menu", None),
    }
    while True:
        print("\nMy charts")
        for key, (label, _) in options.items():
            print(f"  {key}. {label}")
        choice = input("Choose an option: ").strip()
        if choice == "4":
            return
        if choice in options:
            options[choice][1]()
        else:
            print("  Please choose 1-4.")


# ----------------------------------------------------------------------
# Main loop
# ----------------------------------------------------------------------
def main():
    print("========================================")
    print("   Meal Idea Generator (calorie-aware)")
    print("========================================")
    if os.path.exists(DATASET_FILE):
        print("Loading Food.com recipes...")
        print(f"{len(all_meals()):,} meals available.")
    else:
        print(f"Using the built-in list of {len(all_meals())} meals.")
        print("(Run prepare_dataset.py to add the Food.com recipes.)")
    actions = {
        "1": ("Calculate my daily calorie limit", action_calorie_calculator),
        "2": ("Set my favourite foods and foods to avoid", action_food_preferences),
        "3": ("Find meal ideas under a calorie limit", action_find_meals),
        "4": ("Build a full-day meal plan", action_day_plan),
        "5": ("Plan my week + shopping list", action_weekly_plan),
        "6": ("My charts: weight tracker and most eaten foods", action_charts),
        "7": ("Rate this week's meals", action_rate_meals),
        "8": ("Add my own meal", action_add_meal),
        "9": ("Show all meals", action_list_all),
        "10": ("Quit", None),
    }
    while True:
        profile = load_profile() or {}
        limit = profile.get("daily_limit")
        print("\nMain menu" + (f"   (your daily limit: {limit} kcal)" if limit else ""))
        pending = unrated_count()
        if pending:
            print(f"  ** You have {pending} meal(s) to rate - choose option 7 **")
        for key, (label, _) in actions.items():
            print(f"  {key}. {label}")
        choice = input("Choose an option: ").strip()
        if choice == "10":
            print("Goodbye - enjoy your meals!")
            break
        if choice in actions:
            try:
                actions[choice][1]()
            except (KeyboardInterrupt, EOFError):
                print("\n(Cancelled)")
        else:
            print("  Please choose 1-10.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
