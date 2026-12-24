"""
AppData: everything the screens read and save, in one place.

It reuses the command-line app's backend (meal_planner.py and the modules it
imports), so the desktop app and the CLI always behave the same way. The big
recipe file is loaded on a background thread so the window opens straight away.
"""

import os
import threading

import meal_planner as mp
from plan_store import TodayMeals, WeekStore
from ratings import MealRatings
from tracking import FoodHistory, WeightLog

WEEK_JSON = os.path.join(mp.HERE, "my_weekly_plan.json")
NEXT_JSON = os.path.join(mp.HERE, "my_next_week.json")       # next week, planned ahead
TODAY_JSON = os.path.join(mp.HERE, "my_today.json")
INSIGHTS_DIR = os.path.join(mp.HERE, "insights")
DEFAULT_TARGET = 2000      # used until the user works out their own


class AppData:
    def __init__(self):
        self.meals = []
        self.ready = False
        self.error = None
        self._listeners = []

    # ---------- loading the recipes ----------
    def load_in_background(self):
        threading.Thread(target=self._load, daemon=True).start()

    def _load(self):
        try:
            self.meals = mp.all_meals()
            mp.load_patterns()
        except Exception as error:        # shown on screen rather than crashing the app
            self.error = str(error)
        self.ready = True

    @property
    def has_dataset(self):
        return os.path.exists(mp.DATASET_FILE)

    # ---------- profile ----------
    @property
    def profile(self):
        return mp.load_profile() or {}

    def update_profile(self, **changes):
        mp.update_profile(**changes)

    @property
    def daily_target(self):
        return self.profile.get("daily_limit", DEFAULT_TARGET)

    @property
    def meal_limits(self):
        return self.profile.get("meal_limits") or mp.meal_limits(self.daily_target)

    @property
    def diet(self):
        diet = self.profile.get("diet", "any")
        return diet if diet in mp.DIETS else "any"

    def preferences(self):
        return mp.load_preferences()

    def recommender(self, cooldowns=True):
        return mp.load_recommender(cooldowns)

    # ---------- your logs ----------
    def weight_log(self):
        return WeightLog(mp.WEIGHT_FILE)

    def history(self):
        return FoodHistory(mp.HISTORY_FILE)

    def ratings(self):
        return MealRatings(mp.RATINGS_FILE)

    def meals_to_rate(self):
        return mp.meals_to_rate(self.history(), self.ratings())

    def unrated_count(self):
        return mp.unrated_count()

    # ---------- plans ----------
    def weeks(self):
        return WeekStore(WEEK_JSON, NEXT_JSON)

    def saved_week(self):
        """This week's plan (None if there isn't one running now)."""
        return self.weeks().current()

    def next_week(self):
        """Next week's plan, if one has been planned ahead."""
        return self.weeks().upcoming()

    def save_week(self, week):
        self.weeks().save(week)

    def today(self):
        return TodayMeals(TODAY_JSON)

    def search(self, **filters):
        return mp.filter_meals(self.meals, **filters)

    def pools(self, diet, recommender):
        return {t: mp.filter_meals(self.meals, meal_type=t, diet=diet, preferences=recommender)
                for t in mp.MEAL_TYPES}
