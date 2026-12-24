# Hackathon #1 – Meal Idea Generator

A Python app that suggests meal ideas within a calorie limit and plans your meals for the day or the week under a daily calorie target. It uses nearly 98,000 real recipes from Food.com, with calories and protein for each one.

There are two ways to use it, sharing the same saved files:

- **The desktop app** (`desktop_app.py`), built with CustomTkinter - the easiest way in.
- **The command-line app** (`meal_planner.py`), with numbered menus.

## The desktop app

A sidebar takes you to each screen:

| Screen | What you can do |
|---|---|
| **Home** | Today's date, your daily target, today's meals (from this week's plan or meals you added), your latest weight, a reminder when meals are waiting for a rating, and this week's dinners with leftovers marked |
| **My profile & target** | Enter your gender, height (cm, or feet and inches), weight (kg, or stone and pounds) and age, how active your day is, and each type of exercise you do (add, edit or remove). See your BMR, exercise calories per day, maintenance calories and BMI; choose lose weight / maintain / bulk up and how fast; see your daily target, your safe range on a bar, why a target was raised or lowered, your limit per meal and suggested protein. Saved automatically |
| **Food preferences** | Your usual diet (any, vegetarian, vegan, gluten-free, kosher), Love / Like / Avoid buttons for each main ingredient (most common first, with recipe counts; only foods your diet allows are offered - no pork for kosher, no meat or fish for vegetarian, and no meat, fish, eggs or dairy for vegan; vegetarian and vegan also offer meat substitutes), and other foods you love or want to avoid as tags. Shows how many meals are left after the foods you avoid. Changes are saved with the Save preferences button; if you leave the screen or close the app without saving, it asks whether to save them |
| **Find meals** | Search by name or ingredient, meal, calorie limit (starts at your limit for that meal), diet and minimum protein. Favourites come first, with the reason each one was suggested. *Add to today*, *Surprise me*, or *Plan just today* for a full day |
| **Weekly plan** | Choose calories, diet, variety (a different meal every day, or some repeats with how many breakfasts, lunches and dinners) and how many people. With a week already planned, choose whether the new one starts **next week** (planned ahead, leaving this week as it is, and taking over when this week ends) or **today** (replacing this week, after you confirm: days already eaten stay in your food history, and the rest of the old week is taken out). Review the week: click any meal to swap it (5 alternatives at a time, and say why you don't want it), get new snacks for a day, or build a whole new week. *Accept week* saves it and can add it to your food history |
| **Shopping list** | The accepted week's list (switch between this week and next week if both are planned) in supermarket sections, with tick boxes that are remembered, *Print* and *Save as file* |
| **Rate meals** | Rate last week's meals 1-5 (the scale is shown at the top) and see what the app has learned about your tastes |
| **My charts** | Log this week's weight, see your recent weights, and the weight and most-eaten-foods charts. Weights use the unit you chose on your profile (the chart is drawn in pounds if you use stone and pounds) |
| **Food insights** | Four findings from the Food.com analysis, with their charts, statistics and how the planner uses each one, plus the "cooks go in streaks" patterns. *Open the full analysis* opens the notebook's results in your browser |

The recipes load in the background when the app starts, so the window opens straight away. The accepted week is saved to `my_weekly_plan.json` and a week planned ahead to `my_next_week.json`, and meals added for today to `my_today.json` (none of these are uploaded to GitHub).

## Features

## Features

- **Calculate your daily calorie target**: enter your gender, height, weight and age, how active your day is outside exercise, and each type of exercise you do (for example weight training 3 times a week for 60 minutes, or running 3 times a week for 45 minutes). The app estimates the calories each workout burns from its MET value in the Compendium of Physical Activities, adds them to the calories that keep your weight the same, and suggests a daily protein range (1.4–2.0 g per kg if you strength-train at least twice a week or exercise 150+ minutes a week, otherwise 0.8 g per kg). Then choose whether you want to lose weight, maintain or bulk up, and how fast. The app works out your daily target, a limit for each meal, and the expected weekly change, and uses these as defaults for searches and day plans. Your details are saved to `my_profile.json` (not uploaded to GitHub).

  Safety limits keep every target in a healthy range:
  - never below 1,200 kcal a day for women or 1,500 for men, and never more than 25% below maintenance
  - never more than 500 kcal, or 20%, above maintenance when bulking
  - weight loss is blocked if your BMI is under 18.5, and there's a warning about bulking if it's 30 or over
- **Foods you love, like and want to avoid**: mark main ingredients from a list ordered by how common they are in the recipes (chicken, fish & seafood, mushrooms, nuts...) as **love**, **like** or **avoid**, and type any other foods you love or want to avoid as free text (e.g. "cilantro, olives"). Foods to avoid are left out of every search and plan; meals with foods you love are shown first in searches and are 5 times more likely to be picked in plans, and meals with foods you like are twice as likely. (This is based on ingredient lists, so don't rely on it for serious allergies.)
- **Find meals under a calorie limit**: filter by meal type (breakfast, lunch, dinner, snack), diet (vegetarian, vegan, gluten-free, kosher), minimum protein and a keyword or ingredient (e.g. "chicken"). Results are shown 15 at a time, or the app can pick one at random.
- **Build a full-day plan**: breakfast, lunch, dinner and up to two snacks, chosen to get as close as possible to your daily target without going over.
- **Kosher diet option**: every recipe is classified as **meat**, **dairy**, **parve**, **meat (swap dairy)** or **not kosher** from its ingredients. The kosher diet leaves out pork, shellfish, other non-kosher animals, gelatin, and meat cooked with fish. Meat recipes that use dairy are kept, with a parve swap suggested for each dairy ingredient (butter -> margarine, cream -> parve cream, milk -> soy/oat/almond milk, cheese -> parve cheese...), and the swaps are used in the weekly shopping list in their own "Dairy-free (parve) swaps" section. Meat and dairy meals can be eaten on the same day. Each meal shows its category. **Kosher labels are a guide only**: they're worked out from ingredient names and can be wrong, so the app reminds you - when you choose the kosher diet, under kosher results and plans, and on the shopping list - that it's up to you to check the kosher status of every ingredient and product.
- **Plan your week + shopping list**: a 7-day plan (breakfast, lunch, dinner and snacks) that keeps every day close to your calorie target. Choose **a different meal every day**, or **some repeats** - pick how many different breakfasts, lunches and dinners you want (e.g. 2, 3 and 4), and each one is cooked once and eaten on consecutive days as leftovers. It uses your diet and food preferences, and asks **how many people you're cooking for** (saved for next time): calories stay per person, but each meal shows how many servings to cook (e.g. "Cook 6 servings (3 people x 2 days)" for a dinner eaten twice as leftovers) and the shopping list counts servings for the whole household. Food.com doesn't say how many servings each recipe makes, so check the recipe and scale it. Before the week is final you can **review it**: swap any breakfast, lunch or dinner (the app offers 5 alternatives at a time that fit that day's calories, your diet and your tastes - swapping a leftover meal changes every day it's eaten), get new snacks for a day, or build a whole new week. When you swap a meal out you can say why - "just not this week", "not for a while" (rates it 2/5) or "never suggest it again" (rates it 1/5) - and rejected meals aren't offered again while you plan. Once you accept, the app builds a **shopping list** from the week's recipes: different spellings are merged (e.g. "garlic cloves" and "garlic"), items are grouped by supermarket section, and kitchen basics like salt and oil are listed separately. The plan and list can be saved to `my_weekly_plan.txt`.
- **Rate your meals**: at the end of each week, rate the meals you ate (from your food history) out of 5. The main menu reminds you when there are meals to rate, and so does the weekly planner before it plans a new week.

  | Rating | Meaning | What the app does |
  |---|---|---|
  | 1 | I don't want to have this again | Never suggested again |
  | 2 | Let's wait a while before having this again | Held back for 8 weeks after you last had it |
  | 3 | Make this a once a month meal to keep things exciting | Held back for 4 weeks, then suggested more often |
  | 4 | This is good, make it a regular | Suggested more often |
  | 5 | I love this and want it at least once a week | Put in every weekly plan |

  The app also **learns your tastes for new meals**: ingredients and ingredient groups from meals you rate highly make other recipes containing them more likely to be suggested, and ones from low-rated meals make them less likely. After rating, it tells you what it has learned (e.g. "You seem to like: green onions, cumin, eggs"). Ratings are saved to `my_ratings.json`.
- **Learning from real cooks**: patterns from 1.1 million Food.com reviews feed the suggestions - popular, well-rated recipes get a small boost; recipes that real users often made right after something you ate recently get a bigger one; and each week's recipes are put in an order that follows common day-to-day switches between main ingredients (with a variety rule so you don't get chicken every night).
- **Your personalised week summary**: after each weekly plan, the app writes a short note for you - how close each day is to your target, your 5-star meals, why each new meal was picked (e.g. "new for you, with lemon and dill from meals you rated highly", or "Food.com cooks often make this after Jo Mama's Lasagna"), the ingredients the week leans on, and cooking tips like leftovers and long cooks.
- **My charts** (seaborn + matplotlib):
  - **Weight tracker**: log your weight each week, then see it on a chart next to the trend your calorie target should give (e.g. -0.45 kg a week) and the healthy weight range for your height (BMI 18.5-24.9). Saved to `my_weight_log.json`.
  - **Most eaten foods**: when you build a day or weekly plan, you can save its meals to your food history (`my_food_history.json`). The chart shows your top main ingredients, ingredients (not counting basics like salt and oil) and recipes.
  - Charts open in a window and are saved as PNGs in the `charts` folder.
- **Add your own meals**: saved to `my_meals.json` and included in future suggestions.
- **Browse meals**, grouped by type.

## Requirements

Python 3.8 or newer.

- The desktop app uses **CustomTkinter** and **Pillow**. The data preparation scripts use **pandas** and **numpy**, the charts use **matplotlib** and **seaborn**, and the analysis notebook also uses **scipy** and **jupyter**. The command-line app itself uses only Python's standard library. Install them with:

  ```bash
  pip install -r requirements.txt
  ```

  (They come pre-installed with Anaconda.)

## Setup: getting the dataset

The dataset is too large for GitHub, so it isn't included in this repository.

1. Download the [Food.com Recipes and Interactions](https://www.kaggle.com/datasets/shuyangli94/food-com-recipes-and-user-interactions) dataset from Kaggle (free account needed).
2. Unzip `RAW_recipes.csv` and `RAW_interactions.csv` into a `data` folder in this project.
3. Run the one-time clean-up script (under a minute):

   ```bash
   python prepare_dataset.py
   ```

   This creates `data/recipes_clean.csv` with each recipe's meal type, calories, protein in grams, diet tags, ingredients, main-ingredient groups, kosher category and cooking time, and prints a summary per meal type, including an IQR outlier check.

4. Learn patterns from real Food.com users (about 20 seconds):

   ```bash
   python prepare_patterns.py
   ```

   This reads 1.1 million reviews and creates `data/recipe_stats.csv` (popularity and rating per recipe), `data/recipe_next.csv` ("people who made A made B next") and `data/group_transitions.csv` (which main ingredients tend to follow which).

Without the dataset, the app still works using a small built-in list of about 40 meals.

## Data analysis notebook

`analysis.ipynb` explores the recipe data and explains the choices behind the app:

1. **Feature engineering** - protein density, % of calories from protein, cooking-time and calorie bands, diet flags, popularity
2. **Descriptive statistics** - medians, skew and kurtosis by meal type
3. **Exploratory charts (Seaborn and Matplotlib)** - calories by meal type, protein vs calories, a correlation heatmap, vegetarian protein density, kosher categories, main ingredients, cooking time and popularity - each with a written insight
4. **Hypothesis tests (SciPy)** - normality test, Kruskal-Wallis with post-hoc Mann-Whitney (calories by meal type), one-sided Mann-Whitney (vegetarian dinners have less protein), Spearman and Pearson correlation, chi-square test of independence with Cramer's V (kosher category vs meal type), and a bootstrap confidence interval - all with effect sizes
5. **Distribution fitting (SciPy)** - normal, lognormal, gamma and Weibull fitted to dinner calories, compared with AIC and Kolmogorov-Smirnov tests and a Q-Q plot (lognormal fits best)
6. **Sequential patterns** - a lift heatmap of which main ingredients follow which, and the most common "made next" recipe pairs
7. **Conclusions** - how each finding is used in the app

Open it with `jupyter notebook analysis.ipynb` (run `prepare_dataset.py` and `prepare_patterns.py` first).

## Project files

| File | What it does |
|---|---|
| `desktop_app.py` | Starts the desktop app |
| `gui/` | The desktop app: `app.py` (window and sidebar), `base.py` (the `Screen` base class every screen inherits from), `data.py` (loads and saves everything, reusing the backend), `widgets.py` (cards, buttons, dialogs), `theme.py` (colours and fonts) and `screens/` (one file per screen) |
| `units.py` | Converts between cm and feet/inches, and kg and stone/pounds (everything is stored in cm and kg) |
| `plan_store.py` | `SavedWeek` and `TodayMeals` classes: save the accepted week (with shopping list ticks) and today's meals |
| `insights/` | Charts and the exported analysis shown on the Food insights screen |
| `meal_planner.py` | The command-line app: menus, meal search and day plans |
| `calorie_calculator.py` | Backend for the daily calorie calculation and safety limits |
| `exercise.py` | Exercise types with MET values, `Exercise` and `ExerciseRoutine` classes, calories burned and protein range |
| `weekly_plan.py` | Weekly planner, with `EveryDayDifferent` and `SomeRepeats` schedule classes |
| `shopping_list.py` | `ShoppingList` class: turns a weekly plan into a grouped shopping list |
| `kosher.py` | Kosher classification (meat / dairy / parve / not kosher) and parve swaps for dairy in meat recipes |
| `tracking.py` | `WeightLog` and `FoodHistory` classes (both inherit from `JsonStore`) |
| `charts.py` | Weight and most-eaten-foods charts with seaborn and matplotlib |
| `ratings.py` | `MealRatings` class: your 1-5 ratings (inherits from `JsonStore`) |
| `recommender.py` | `Recommender` class: combines food preferences, ratings and history to decide what to suggest, and learns your tastes |
| `models.py` | `Meal` base class with `Breakfast`, `Lunch`, `Dinner` and `Snack` subclasses (each with its own calorie limits and tips) |
| `patterns.py` | `Patterns` class: popularity and sequential patterns learned from Food.com users |
| `summary.py` | Writes the personalised weekly summary |
| `prepare_patterns.py` | One-time mining of the Food.com review history, using pandas and numpy |
| `analysis.ipynb` | Data analysis notebook: statistics, EDA charts, SciPy tests and distribution fitting |
| `preferences.py` | `FoodPreferences` class: favourite foods and foods to avoid |
| `ingredients.py` | Main-ingredient groups and matching, shared by the app and the data preparation |
| `prepare_dataset.py` | One-time clean-up of the Food.com dataset, using pandas and numpy |
| `requirements.txt` | Packages needed for the desktop app, charts, data preparation and notebook |
| `test_units.py`, `test_desktop_app.py`, `test_plan_store.py`, `test_exercise.py`, `test_household.py`, `test_review.py`, `test_calorie_calculator.py`, `test_preferences.py`, `test_weekly_plan.py`, `test_kosher.py`, `test_tracking.py`, `test_ratings.py`, `test_models.py`, `test_patterns.py` | Automated tests |

## How to run

The desktop app:

```bash
python desktop_app.py
```

The command-line app:

```bash
python meal_planner.py
```

Then choose an option from the menu.

To run the tests:

```bash
python -m unittest -v
```

(`test_desktop_app.py` opens the app in a hidden window to check every screen; it's skipped if CustomTkinter isn't installed.)

## Data notes

- Calories are per serving, as listed on Food.com.
- Plant-based foods aren't counted as the animal food they replace: "vegetarian ground beef", "soy chorizo", seitan and veggie burgers are **meat substitutes**, and vegan egg replacers, plant milks (soy, oat, almond...), vegan cheese and soy yogurt don't count as eggs or dairy. Because Food.com's diet tags are sometimes wrong, the vegetarian diet also leaves out any recipe that contains meat or fish, and the vegan diet any that contains meat, fish, eggs or dairy (e.g. a "vegan" salad topped with feta). After changing `ingredients.py`, run `prepare_dataset.py` again to update the recipe file.
- Food.com lists ingredient names without quantities, so the shopping list shows how many recipes and meals each item is for rather than amounts.
- Food.com gives protein as a percentage of the daily value; `prepare_dataset.py` converts it to grams using a daily value of 50 g.
- Meal types come from Food.com's tags (breakfast/brunch, lunch, snacks, main-dish → dinner). Recipes without one of these tags, or with unrealistic calorie or protein values, are left out.

Dataset credit: Majumder, B. P., Li, S., Ni, J., & McAuley, J. (2019). *Generating Personalized Recipes from Historical User Preferences.* EMNLP 2019.
