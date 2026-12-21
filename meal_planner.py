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

MEAL_TYPES = ["breakfast", "lunch", "dinner", "snack"]
DIETS = ["any", "vegetarian", "vegan", "gluten-free"]
HERE = os.path.dirname(os.path.abspath(__file__))
CUSTOM_FILE = os.path.join(HERE, "my_meals.json")
DATASET_FILE = os.path.join(HERE, "data", "recipes_clean.csv")
PROFILE_FILE = os.path.join(HERE, "my_profile.json")
PAGE_SIZE = 15          # how many results to show at a time
_dataset_cache = None

# --- Daily calorie calculator settings ---
# Activity multipliers for the Mifflin-St Jeor equation
ACTIVITY_LEVELS = [
    ("Sedentary (little or no exercise)", 1.2),
    ("Lightly active (exercise 1-3 days a week)", 1.375),
    ("Moderately active (exercise 3-5 days a week)", 1.55),
    ("Very active (exercise 6-7 days a week)", 1.725),
    ("Extra active (physical job plus training)", 1.9),
]
GOALS = [
    ("Maintain my weight", 0),
    ("Lose weight slowly (about 0.25 kg a week)", -250),
    ("Lose weight (about 0.5 kg a week)", -500),
    ("Gain weight slowly (about 0.25 kg a week)", 250),
]
# Common minimums - going lower isn't advised without medical supervision
MIN_DAILY_CALORIES = {"male": 1500, "female": 1200}
# How the daily limit is split across meals
MEAL_SPLIT = {"breakfast": 0.25, "lunch": 0.35, "dinner": 0.30, "snack": 0.10}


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
            _dataset_cache.append({
                "name": row["name"],
                "type": row["type"],
                "calories": int(row["calories"]),
                "protein": int(row["protein"]),
                "tags": [t for t in row["tags"].split(";") if t],
                "ingredients": [i for i in row["ingredients"].split(";") if i],
                "minutes": int(row["minutes"] or 0),
            })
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
    return MEALS + load_dataset() + load_custom_meals()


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


# ----------------------------------------------------------------------
# Daily calorie calculation
# ----------------------------------------------------------------------
def calculate_bmr(gender, weight_kg, height_cm, age):
    """Basal metabolic rate (calories burned at rest), Mifflin-St Jeor equation."""
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    return base + 5 if gender == "male" else base - 161


def calculate_daily_limit(gender, weight_kg, height_cm, age, activity_factor, goal_adjustment):
    """Returns (bmr, maintenance calories, daily limit, whether the minimum was applied)."""
    bmr = calculate_bmr(gender, weight_kg, height_cm, age)
    maintenance = bmr * activity_factor
    limit = maintenance + goal_adjustment
    floor = MIN_DAILY_CALORIES[gender]
    raised = limit < floor
    limit = max(limit, floor)
    # Round to the nearest 10 - the formula isn't more precise than that
    return round(bmr), round(maintenance, -1), int(round(limit, -1)), raised


def meal_limits(daily_limit):
    return {t: int(round(daily_limit * share, -1)) for t, share in MEAL_SPLIT.items()}


# ----------------------------------------------------------------------
# Core logic
# ----------------------------------------------------------------------
def filter_meals(meals, max_calories=None, meal_type=None, diet="any", min_protein=0, keyword=""):
    """Return meals matching every given filter, sorted by calories.
    keyword matches the meal name or any ingredient (case-insensitive)."""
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
        if diet != "any" and diet not in m["tags"]:
            continue
        if m.get("protein", 0) < min_protein:
            continue
        result.append(m)
    return sorted(result, key=lambda m: m["calories"])


def build_day_plan(daily_target, diet="any", attempts=3000):
    """
    Randomly combine breakfast + lunch + dinner (+ up to 2 snacks) and keep
    the combination that gets closest to the daily target without going over.
    """
    meals = all_meals()
    pools = {t: filter_meals(meals, meal_type=t, diet=diet) for t in MEAL_TYPES}

    for t in ["breakfast", "lunch", "dinner"]:
        if not pools[t]:
            return None, f"No {t} options match the '{diet}' diet."

    best_plan, best_total = None, -1
    for _ in range(attempts):
        plan = [random.choice(pools[t]) for t in ["breakfast", "lunch", "dinner"]]
        if pools["snack"]:
            n_snacks = random.randint(0, 2)
            plan += random.sample(pools["snack"], min(n_snacks, len(pools["snack"])))
        total = sum(m["calories"] for m in plan)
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
def show_meal(m, index=None, details=True):
    prefix = f"{index:>2}. " if index is not None else "  - "
    tags = f" [{', '.join(m['tags'])}]" if m["tags"] else ""
    minutes = f", {m['minutes']} min" if m.get("minutes") else ""
    print(f"{prefix}{m['name']}  -  {m['calories']} kcal, {m.get('protein', 0)} g protein{minutes}{tags}")
    if details and m.get("ingredients"):
        ingredients = m["ingredients"]
        shown = ", ".join(ingredients[:8]) + (f" (+{len(ingredients) - 8} more)" if len(ingredients) > 8 else "")
        print(f"      Ingredients: {shown}")


def show_plan(plan, target):
    print("\n=========== Your meal plan ===========")
    order = {t: i for i, t in enumerate(MEAL_TYPES)}
    for m in sorted(plan, key=lambda m: order[m["type"]]):
        print(f"\n{m['type'].upper()}")
        show_meal(m)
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
def action_calorie_calculator():
    print("\nDaily calorie calculator")
    print("Works out roughly how many calories you can eat a day, using the")
    print("Mifflin-St Jeor equation. It's an estimate for adults, not medical advice.\n")
    gender = ask_choice("Gender?", ["male", "female"])
    height = ask_number("Height in cm (e.g. 170): ", 120, 230)
    weight = ask_number("Current weight in kg (e.g. 70.5): ", 30, 300)
    age = int(ask_number("Age in years: ", 18, 100))
    activity_label = ask_choice("How active are you?", [label for label, _ in ACTIVITY_LEVELS])
    activity = dict(ACTIVITY_LEVELS)[activity_label]
    goal_label = ask_choice("What's your goal?", [label for label, _ in GOALS])
    adjustment = dict(GOALS)[goal_label]

    bmr, maintenance, limit, raised = calculate_daily_limit(gender, weight, height, age, activity, adjustment)
    per_meal = meal_limits(limit)
    bmi = weight / (height / 100) ** 2

    print("\n======== Your daily calories ========")
    print(f"Calories burned at rest (BMR):  {bmr} kcal")
    print(f"Calories to maintain weight:    {maintenance:.0f} kcal")
    print(f"Your daily limit ({goal_label.split(' (')[0].lower()}): {limit} kcal")
    if raised:
        print(f"  (Raised to the recommended minimum of {MIN_DAILY_CALORIES[gender]} kcal a day.)")
    print(f"\nBMI: {bmi:.1f}")
    print("\nSuggested limit per meal:")
    for t in MEAL_TYPES:
        print(f"  {t.capitalize():<10} {per_meal[t]} kcal")
    print("=====================================")

    save_profile({"gender": gender, "height_cm": height, "weight_kg": weight, "age": age,
                  "activity": activity_label, "goal": goal_label,
                  "daily_limit": limit, "meal_limits": per_meal})
    print("\nSaved. Meal searches and day plans will now use these limits by default.")


def action_find_meals():
    profile = load_profile()
    meal_type = ask_choice("\nMeal type?", MEAL_TYPES, allow_blank=True)
    if profile:
        default = profile["meal_limits"][meal_type] if meal_type else profile["daily_limit"]
        limit = ask_int(f"Maximum calories per meal (Enter for your limit of {default}): ",
                        minimum=1, allow_blank=True) or default
    else:
        limit = ask_int("Maximum calories per meal: ", minimum=1)
    diet = ask_choice("Diet?", DIETS)
    min_protein = ask_int("Minimum protein in grams (Enter to skip): ", allow_blank=True) or 0
    keyword = input("Keyword or ingredient, e.g. chicken (Enter to skip): ")

    results = filter_meals(all_meals(), limit, meal_type, diet, min_protein, keyword)
    if not results:
        print("\nNo meals match those filters. Try a higher calorie limit or fewer filters.")
        return

    # With a big dataset there can be thousands of matches,
    # so show a random handful at a time, sorted by calories.
    random.shuffle(results)
    print(f"\nFound {len(results):,} meal idea(s).")
    start = 0
    while start < len(results):
        page = sorted(results[start:start + PAGE_SIZE], key=lambda m: m["calories"])
        print()
        for i, m in enumerate(page, start + 1):
            show_meal(m, i)
        start += PAGE_SIZE
        if start >= len(results) or \
                input(f"\nShow {PAGE_SIZE} more? (y/n): ").strip().lower() != "y":
            break

    if input("\nPick one at random for me? (y/n): ").strip().lower() == "y":
        print("\nTry this:")
        show_meal(random.choice(results))


def action_day_plan():
    profile = load_profile()
    if profile:
        target = ask_int(f"\nDaily calorie target (Enter for your limit of {profile['daily_limit']}): ",
                         minimum=500, allow_blank=True) or profile["daily_limit"]
    else:
        print("\nTip: use 'Calculate my daily calorie limit' to work out your target.")
        target = ask_int("Daily calorie target (e.g. 1800): ", minimum=500)
    diet = ask_choice("Diet?", DIETS)
    while True:
        plan, error = build_day_plan(target, diet)
        if error:
            print("\n" + error)
            return
        show_plan(plan, target)
        if input("\nGenerate a different plan? (y/n): ").strip().lower() != "y":
            break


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
        "2": ("Find meal ideas under a calorie limit", action_find_meals),
        "3": ("Build a full-day meal plan", action_day_plan),
        "4": ("Add my own meal", action_add_meal),
        "5": ("Show all meals", action_list_all),
        "6": ("Quit", None),
    }
    while True:
        profile = load_profile()
        print("\nMain menu" + (f"   (your daily limit: {profile['daily_limit']} kcal)" if profile else ""))
        for key, (label, _) in actions.items():
            print(f"  {key}. {label}")
        choice = input("Choose an option: ").strip()
        if choice == "6":
            print("Goodbye - enjoy your meals!")
            break
        if choice in actions:
            try:
                actions[choice][1]()
            except (KeyboardInterrupt, EOFError):
                print("\n(Cancelled)")
        else:
            print("  Please choose 1-6.")


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nGoodbye!")
