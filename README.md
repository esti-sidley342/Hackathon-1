# Hackathon #1 – Meal Idea Generator

A command-line Python app that suggests meal ideas within a calorie limit and builds full-day meal plans under a daily calorie target. It uses nearly 98,000 real recipes from Food.com, with calories and protein for each one.

## Features

- **Calculate your daily calorie target**: enter your gender, height, weight, age and activity level to see the calories that keep your weight the same. Then choose whether you want to lose weight, maintain or bulk up, and how fast. The app works out your daily target, a limit for each meal, and the expected weekly change, and uses these as defaults for searches and day plans. Your details are saved to `my_profile.json` (not uploaded to GitHub).

  Safety limits keep every target in a healthy range:
  - never below 1,200 kcal a day for women or 1,500 for men, and never more than 25% below maintenance
  - never more than 500 kcal, or 20%, above maintenance when bulking
  - weight loss is blocked if your BMI is under 18.5, and there's a warning about bulking if it's 30 or over
- **Favourite foods and foods to avoid**: tick main ingredients from a list ordered by how common they are in the recipes (chicken, fish & seafood, mushrooms, nuts...), and type any other foods as free text (e.g. "cilantro, olives"). Foods to avoid are left out of every search and plan; meals with your favourites are shown first in searches and are 5 times more likely to be picked in day plans. (This is based on ingredient lists, so don't rely on it for serious allergies.)
- **Find meals under a calorie limit**: filter by meal type (breakfast, lunch, dinner, snack), diet (vegetarian, vegan, gluten-free, kosher), minimum protein and a keyword or ingredient (e.g. "chicken"). Results are shown 15 at a time, or the app can pick one at random.
- **Build a full-day plan**: breakfast, lunch, dinner and up to two snacks, chosen to get as close as possible to your daily target without going over.
- **Kosher diet option**: every recipe is classified as **meat**, **dairy**, **parve**, **meat (swap dairy)** or **not kosher** from its ingredients. The kosher diet leaves out pork, shellfish, other non-kosher animals, gelatin, and meat cooked with fish. Meat recipes that use dairy are kept, with a parve swap suggested for each dairy ingredient (butter -> margarine, cream -> parve cream, milk -> soy/oat/almond milk, cheese -> parve cheese...), and the swaps are used in the weekly shopping list in their own "Dairy-free (parve) swaps" section. Meat and dairy meals can be eaten on the same day. Each meal shows its category. (This works from ingredient names; it can't check kosher certification or slaughter.)
- **Plan your week + shopping list**: a 7-day plan (breakfast, lunch, dinner and snacks) that keeps every day close to your calorie target. Choose **a different meal every day**, or **some repeats** - pick how many different breakfasts, lunches and dinners you want (e.g. 2, 3 and 4), and each one is cooked once and eaten on consecutive days as leftovers. It uses your diet and food preferences. The app then builds a **shopping list** from the week's recipes: different spellings are merged (e.g. "garlic cloves" and "garlic"), items are grouped by supermarket section, and kitchen basics like salt and oil are listed separately. The plan and list can be saved to `my_weekly_plan.txt`.
- **Add your own meals**: saved to `my_meals.json` and included in future suggestions.
- **Browse meals**, grouped by type.

## Requirements

Python 3.8 or newer.

- The app (`meal_planner.py`) uses only Python's standard library.
- The data preparation script (`prepare_dataset.py`) uses **pandas** and **numpy**. Install them with:

  ```bash
  pip install -r requirements.txt
  ```

  (They come pre-installed with Anaconda.)

## Setup: getting the dataset

The dataset is too large for GitHub, so it isn't included in this repository.

1. Download the [Food.com Recipes and Interactions](https://www.kaggle.com/datasets/shuyangli94/food-com-recipes-and-user-interactions) dataset from Kaggle (free account needed).
2. Unzip `RAW_recipes.csv` into a `data` folder in this project.
3. Run the one-time clean-up script (under a minute):

   ```bash
   python prepare_dataset.py
   ```

   This creates `data/recipes_clean.csv` with each recipe's meal type, calories, protein in grams, diet tags, ingredients, main-ingredient groups, kosher category and cooking time, and prints a summary per meal type, including an IQR outlier check.

Without the dataset, the app still works using a small built-in list of about 40 meals.

## Project files

| File | What it does |
|---|---|
| `meal_planner.py` | The app: menus, meal search and day plans |
| `calorie_calculator.py` | Backend for the daily calorie calculation and safety limits |
| `weekly_plan.py` | Weekly planner, with `EveryDayDifferent` and `SomeRepeats` schedule classes |
| `shopping_list.py` | `ShoppingList` class: turns a weekly plan into a grouped shopping list |
| `kosher.py` | Kosher classification (meat / dairy / parve / not kosher) and parve swaps for dairy in meat recipes |
| `preferences.py` | `FoodPreferences` class: favourite foods and foods to avoid |
| `ingredients.py` | Main-ingredient groups and matching, shared by the app and the data preparation |
| `prepare_dataset.py` | One-time clean-up of the Food.com dataset, using pandas and numpy |
| `requirements.txt` | Packages needed for the data preparation |
| `test_calorie_calculator.py`, `test_preferences.py`, `test_weekly_plan.py`, `test_kosher.py` | Automated tests |

## How to run

```bash
python meal_planner.py
```

Then choose an option from the menu.

To run the tests:

```bash
python -m unittest -v
```

## Data notes

- Calories are per serving, as listed on Food.com.
- Food.com lists ingredient names without quantities, so the shopping list shows how many recipes and meals each item is for rather than amounts.
- Food.com gives protein as a percentage of the daily value; `prepare_dataset.py` converts it to grams using a daily value of 50 g.
- Meal types come from Food.com's tags (breakfast/brunch, lunch, snacks, main-dish → dinner). Recipes without one of these tags, or with unrealistic calorie or protein values, are left out.

Dataset credit: Majumder, B. P., Li, S., Ni, J., & McAuley, J. (2019). *Generating Personalized Recipes from Historical User Preferences.* EMNLP 2019.
