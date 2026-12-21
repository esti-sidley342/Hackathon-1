# Hackathon #1 – Meal Idea Generator

A command-line Python app that suggests meal ideas within a calorie limit and builds full-day meal plans under a daily calorie target. It uses nearly 98,000 real recipes from Food.com, with calories and protein for each one.

## Features

- **Calculate your daily calorie limit**: enter your gender, height, weight, age, activity level and goal (maintain, lose or gain weight). The app estimates your calories with the Mifflin–St Jeor equation, suggests a limit for each meal, and uses these as defaults for searches and day plans. Your details are saved to `my_profile.json` (not uploaded to GitHub).
- **Find meals under a calorie limit**: filter by meal type (breakfast, lunch, dinner, snack), diet (vegetarian, vegan, gluten-free), minimum protein and a keyword or ingredient (e.g. "chicken"). Results are shown 15 at a time, or the app can pick one at random.
- **Build a full-day plan**: breakfast, lunch, dinner and up to two snacks, chosen to get as close as possible to your daily target without going over.
- **Add your own meals**: saved to `my_meals.json` and included in future suggestions.
- **Browse meals**, grouped by type.

## Requirements

Python 3.8 or newer. No external packages are needed.

## Setup: getting the dataset

The dataset is too large for GitHub, so it isn't included in this repository.

1. Download the [Food.com Recipes and Interactions](https://www.kaggle.com/datasets/shuyangli94/food-com-recipes-and-user-interactions) dataset from Kaggle (free account needed).
2. Unzip `RAW_recipes.csv` into a `data` folder in this project.
3. Run the one-time clean-up script (about a minute):

   ```bash
   python prepare_dataset.py
   ```

   This creates `data/recipes_clean.csv` with each recipe's meal type, calories, protein in grams, diet tags, ingredients and cooking time.

Without the dataset, the app still works using a small built-in list of about 40 meals.

## How to run

```bash
python meal_planner.py
```

Then choose an option from the menu.

## Data notes

- Calories are per serving, as listed on Food.com.
- Food.com gives protein as a percentage of the daily value; `prepare_dataset.py` converts it to grams using a daily value of 50 g.
- Meal types come from Food.com's tags (breakfast/brunch, lunch, snacks, main-dish → dinner). Recipes without one of these tags, or with unrealistic calorie or protein values, are left out.

Dataset credit: Majumder, B. P., Li, S., Ni, J., & McAuley, J. (2019). *Generating Personalized Recipes from Historical User Preferences.* EMNLP 2019.
