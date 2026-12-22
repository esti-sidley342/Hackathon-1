"""
Weekly meal plans.

Builds a 7-day plan (breakfast, lunch, dinner + snacks each day) that keeps
every day close to the user's daily calorie target without going over.

The user chooses how much variety they want, using a "schedule" class:
  - EveryDayDifferent: a different breakfast, lunch and dinner every day
  - SomeRepeats: a set number of different meals per meal type, each cooked
    once and eaten on consecutive days (e.g. Monday's dinner again on Tuesday)

Both schedules share the same interface (days_for_meal), so the planner can
use either one without knowing which it has (polymorphism).
"""

import random
import textwrap
from functools import reduce

from kosher import KOSHER_DISCLAIMER, MEAT_SWAP, dairy_swaps
from models import MEAL_CLASSES
from preferences import FoodPreferences

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MAIN_MEALS = ["breakfast", "lunch", "dinner"]


# ----------------------------------------------------------------------
# Schedules: how often meals repeat during the week
# ----------------------------------------------------------------------
class MealSchedule:
    """Base class. Decides which recipe (0, 1, 2...) is eaten on each day."""

    name = "Schedule"

    def distinct_meals(self, meal_type):
        """How many different recipes of this meal type the week needs."""
        raise NotImplementedError

    def days_for_meal(self, meal_type):
        """A list of 7 numbers: which recipe is eaten on each day.
        E.g. [0, 0, 1, 1, 2, 2, 3] = recipe 0 on Mon and Tue, recipe 1 on Wed and Thu..."""
        n = self.distinct_meals(meal_type)
        # Split 7 days into n blocks of consecutive days, as evenly as possible
        sizes = [len(DAYS) // n + (1 if i < len(DAYS) % n else 0) for i in range(n)]
        return reduce(lambda days, item: days + [item[0]] * item[1], enumerate(sizes), [])

    def describe(self):
        return self.name


class EveryDayDifferent(MealSchedule):
    name = "A different meal every day"

    def distinct_meals(self, meal_type):
        return len(DAYS)


class SomeRepeats(MealSchedule):
    """Cook fewer recipes and eat each one on consecutive days (leftovers)."""

    name = "Some repeats"
    DEFAULTS = {"breakfast": 2, "lunch": 3, "dinner": 4}

    def __init__(self, counts=None):
        counts = {**self.DEFAULTS, **(counts or {})}
        for meal_type, n in counts.items():
            if meal_type not in MAIN_MEALS:
                raise ValueError(f"Unknown meal type: {meal_type}")
            if not 1 <= n <= len(DAYS):
                raise ValueError(f"Number of different {meal_type}s must be 1-7, not {n}")
        self._counts = counts

    def distinct_meals(self, meal_type):
        return self._counts[meal_type]

    def describe(self):
        plural = lambda word, n: word if n == 1 else (word + "es" if word.endswith("ch") else word + "s")
        parts = [f"{self._counts[t]} {plural(t, self._counts[t])}" for t in MAIN_MEALS]
        return f"{self.name} ({', '.join(parts)} for the week)"


# ----------------------------------------------------------------------
# The plan itself
# ----------------------------------------------------------------------
class WeeklyPlan:
    """Holds the meals for each day and works out totals."""

    def __init__(self, days, target, schedule, kosher=False, people=1):
        self.days = days            # list of 7 dicts: {"breakfast": meal, ..., "snacks": [meals]}
        self.target = target        # calories per person
        self.schedule = schedule
        self.kosher = kosher
        self.people = people        # how many people the household cooks for

    @property
    def people(self):
        return self._people

    @people.setter
    def people(self, n):
        if not isinstance(n, int) or not 1 <= n <= 20:
            raise ValueError("Household size must be a whole number from 1 to 20")
        self._people = n

    def servings_to_cook(self, day_index, meal_type):
        """Servings to cook on this day: one per person for every day the recipe
        is eaten from here on (so leftovers are cooked in one go). 0 on leftover days."""
        if self.is_leftover(day_index, meal_type):
            return 0
        recipe = self.days[day_index][meal_type]
        days = 1
        while day_index + days < len(self.days) and self.days[day_index + days][meal_type] is recipe:
            days += 1
        return days * self.people

    @staticmethod
    def day_meals(day):
        return [day[t] for t in MAIN_MEALS] + day["snacks"]

    def day_total(self, i, field="calories"):
        return sum(m.get(field, 0) for m in self.day_meals(self.days[i]))

    def all_meals_eaten(self):
        """Every meal eaten during the week, repeats included."""
        return [m for day in self.days for m in self.day_meals(day)]

    def unique_recipes(self):
        seen = {}
        for m in self.all_meals_eaten():
            seen.setdefault(id(m), m)
        return list(seen.values())

    def is_leftover(self, i, meal_type):
        """True if this day's meal is the same recipe as the day before."""
        return i > 0 and self.days[i][meal_type] is self.days[i - 1][meal_type]

    def average(self, field="calories"):
        return round(sum(self.day_total(i, field) for i in range(len(self.days))) / len(self.days))

    def shortfall(self):
        """Total calories under target across the week (lower is better)."""
        return sum(self.target - self.day_total(i) for i in range(len(self.days)))

    def days_with(self, meal_type, recipe):
        """Every day (index) that has this recipe for this meal - more than one if it's leftovers."""
        return [i for i, day in enumerate(self.days) if day[meal_type] is recipe]

    def day_lines(self, i, preferences=None):
        """The text for one day of the plan."""
        label = lambda m: f"  [{m.get('kosher')}]" if self.kosher else ""
        day = self.days[i]
        lines = [f"\n{DAYS[i].upper()}  -  {self.day_total(i)} kcal, {self.day_total(i, 'protein')} g protein"]
        for t in MAIN_MEALS:
            m = day[t]
            note = "  (leftovers from yesterday)" if self.is_leftover(i, t) else ""
            star = " *" if preferences and preferences.favourite_matches(m) else ""
            lines.append(f"  {t.capitalize():<10} {m['name']}{star}  -  {m['calories']} kcal"
                         f"{label(m)}{note}")
            servings = self.servings_to_cook(i, t)
            if servings > 1:
                days = servings // self.people
                how = (f"{self.people} people x {days} days" if self.people > 1 and days > 1
                       else f"{self.people} people" if self.people > 1 else f"{days} days")
                lines.append(f"  {'':<10} Cook {servings} servings ({how})")
            if self.kosher and m.get("kosher") == MEAT_SWAP and not note:
                swaps = "; ".join(f"{a} -> {b}" for a, b in dairy_swaps(m.get("ingredients", [])))
                lines.append(f"  {'':<10} Kosher swaps: {swaps}")
        for s in day["snacks"]:
            times = f"  (x{self.people})" if self.people > 1 else ""
            lines.append(f"  {'Snack':<10} {s['name']}  -  {s['calories']} kcal{label(s)}{times}")
        return lines

    def to_text(self, preferences=None):
        lines = ["=" * 60, f"WEEKLY MEAL PLAN  -  {self.schedule.describe()}",
                 f"Daily target: {self.target} kcal" + (" per person  |  Household of "
                                                         f"{self.people}" if self.people > 1 else "")
                 + ("  |  Kosher" if self.kosher else ""), "=" * 60]
        for i in range(len(self.days)):
            lines.extend(self.day_lines(i, preferences))
        lines.append("\n" + "-" * 60)
        lines.append(f"Average per day: {self.average()} kcal, {self.average('protein')} g protein")
        lines.append(f"Different recipes to cook: {len(self.unique_recipes())}")
        if preferences and not preferences.is_empty:
            lines.append("* = a favourite food, a meal you rated 4-5, or ingredients you rate highly")
        if self.kosher:
            lines.append("Kosher: meat recipes that use dairy show parve swaps "
                         "(already used in the shopping list).")
            lines.append(textwrap.fill("PLEASE NOTE: " + KOSHER_DISCLAIMER, width=78))
        return "\n".join(lines)


# ----------------------------------------------------------------------
# Building a plan
# ----------------------------------------------------------------------
class WeeklyPlanner:
    """Picks recipes for a week that fit the daily target, schedule and preferences."""

    # Largest share of the daily target that one meal may take
    MAX_SHARE = {t: cls.max_share for t, cls in MEAL_CLASSES.items()}

    def __init__(self, pools, daily_target, schedule, preferences=None, attempts=300, kosher=False):
        """kosher=True labels meals meat / dairy / parve and suggests parve swaps
        (the pools should already contain only kosher recipes)."""
        """pools: {"breakfast": [meals], "lunch": [...], "dinner": [...], "snack": [...]},
        already filtered for diet and foods to avoid."""
        self.target = daily_target
        self.schedule = schedule
        self.preferences = preferences or FoodPreferences()
        self.attempts = attempts
        self.kosher = kosher
        for t in MAIN_MEALS:
            if not pools.get(t):
                raise ValueError(f"No {t} recipes match your diet and foods to avoid.")
        # Leave out recipes too big for one meal of this day, so most tries fit
        self.pools = {}
        for t, pool in pools.items():
            cap = daily_target * self.MAX_SHARE.get(t, 1)
            self.pools[t] = [m for m in pool if m["calories"] <= cap] or pool
        self._weights = {t: list(map(self.preferences.weight, pool)) for t, pool in self.pools.items()}

    def _pick_distinct(self, meal_type, n):
        """n different recipes, favourites more likely. Repeats only if the pool is too small."""
        pool, weights = self.pools[meal_type], self._weights[meal_type]
        # Meals that must be in every week (rated 5/5) go in first
        must = getattr(self.preferences, "must_include", None)
        required = [m for m in pool if must(m)] if must else []
        random.shuffle(required)
        chosen = required[:n]
        names = {m["name"] for m in chosen}
        if len(chosen) == n:
            return chosen
        for _ in range(20):
            for m in random.choices(pool, weights=weights, k=n * 2):
                if m["name"] not in names:
                    chosen.append(m)
                    names.add(m["name"])
                if len(chosen) == n:
                    return chosen
        return (chosen * n)[:n] if chosen else random.choices(pool, k=n)

    def _best_snacks(self, room, used, exclude=()):
        """Up to 2 snacks that fill `room` calories as closely as possible
        without going over, preferring snacks not already used this week.
        Snacks named in `exclude` are never picked."""
        exclude = set(exclude)
        snacks = [s for s in self.pools.get("snack", [])
                  if s["calories"] <= room and s["name"] not in exclude]
        if not snacks:
            return []
        fresh = [s for s in snacks if s["name"] not in used] or snacks
        best, best_total = [], 0
        for _ in range(40):
            k = random.choice([1, 2]) if len(fresh) > 1 else 1
            combo = random.sample(fresh, k)
            total = sum(s["calories"] for s in combo)
            if best_total < total <= room:
                best, best_total = combo, total
        return best

    def _try_once(self, recipes=None):
        """One attempt at a week. recipes: {meal type: [recipes in order]}, picked if not given."""
        if recipes is None:
            recipes = {t: self._pick_distinct(t, self.schedule.distinct_meals(t)) for t in MAIN_MEALS}
        slots = {t: self.schedule.days_for_meal(t) for t in MAIN_MEALS}
        days, used_snacks = [], set()
        for d in range(len(DAYS)):
            day = {t: recipes[t][slots[t][d]] for t in MAIN_MEALS}
            core = sum(day[t]["calories"] for t in MAIN_MEALS)
            if core > self.target:
                return None                       # this day is over target - try again
            day["snacks"] = self._best_snacks(self.target - core, used_snacks)
            used_snacks.update(s["name"] for s in day["snacks"])
            days.append(day)
        plan = WeeklyPlan(days, self.target, self.schedule, self.kosher)
        plan.recipes = recipes
        return plan

    # ---------- reviewing a plan: swapping meals the user doesn't want ----------
    def calorie_room(self, plan, day_index, meal_type):
        """Most calories a replacement can have: it must fit every day the current
        recipe is eaten (leftover days too), next to that day's other main meals."""
        current = plan.days[day_index][meal_type]
        rooms = []
        for i in plan.days_with(meal_type, current):
            others = sum(plan.days[i][t]["calories"] for t in MAIN_MEALS if t != meal_type)
            rooms.append(self.target - others)
        return min(rooms)

    def alternatives(self, plan, day_index, meal_type, n=5, exclude=()):
        """Up to n different recipes that could replace this meal: they fit the calorie
        room, aren't already in the week, and follow the user's preferences (weighted)."""
        room = self.calorie_room(plan, day_index, meal_type)
        in_week = {m["name"] for m in plan.unique_recipes()}
        skip = in_week | set(exclude)
        pool = [(m, w) for m, w in zip(self.pools[meal_type], self._weights[meal_type])
                if m["calories"] <= room and m["name"] not in skip]
        if not pool:
            return []
        meals, weights = zip(*pool)
        picked, names = [], set()
        for m in random.choices(meals, weights=weights, k=n * 6):
            if m["name"] not in names:
                picked.append(m)
                names.add(m["name"])
            if len(picked) == n:
                break
        return picked

    def exclude_recipe(self, name):
        """Stop offering a recipe for the rest of this planning session (e.g. one the user rejected)."""
        for t in list(self.pools):
            keep = [i for i, m in enumerate(self.pools[t]) if m["name"] != name]
            if len(keep) < len(self.pools[t]) and keep:
                self.pools[t] = [self.pools[t][i] for i in keep]
                self._weights[t] = [self._weights[t][i] for i in keep]

    def swap(self, plan, day_index, meal_type, new_recipe):
        """Replace a meal on every day it's eaten (so leftovers change too), then refit
        those days' snacks so each day stays close to the target. Returns the changed days."""
        old = plan.days[day_index][meal_type]
        changed = plan.days_with(meal_type, old)
        for i in changed:
            plan.days[i][meal_type] = new_recipe
        if getattr(plan, "recipes", None):
            plan.recipes[meal_type] = [new_recipe if r is old else r for r in plan.recipes[meal_type]]
        for i in changed:
            self.refit_snacks(plan, i)
        plan.edited = True
        return changed

    def refit_snacks(self, plan, day_index, avoid=()):
        """Pick new snacks for one day to fill the calorie gap (not ones in `avoid`)."""
        core = sum(plan.days[day_index][t]["calories"] for t in MAIN_MEALS)
        used = {s["name"] for i, d in enumerate(plan.days) if i != day_index for s in d["snacks"]}
        plan.days[day_index]["snacks"] = self._best_snacks(self.target - core, used, exclude=avoid)
        plan.edited = True

    def _in_learned_order(self, plan):
        """Re-order each meal type's recipes to follow real day-to-day patterns
        (if the recommender has them), then refit the snacks. Keeps the original
        if the new order doesn't fit the calories as well."""
        patterns = getattr(self.preferences, "patterns", None)
        if patterns is None:
            return plan
        ordered = {t: patterns.order(plan.recipes[t]) for t in MAIN_MEALS}
        best = plan
        for _ in range(10):                       # a few snack refits; keep the closest
            candidate = self._try_once(ordered)
            if candidate and candidate.shortfall() <= best.shortfall() + 10 * len(DAYS):
                if best is plan or candidate.shortfall() < best.shortfall():
                    best = candidate
        return best

    def build(self):
        best = None
        for _ in range(self.attempts):
            plan = self._try_once()
            if plan and (best is None or plan.shortfall() < best.shortfall()):
                best = plan
                if best.shortfall() <= 30 * len(DAYS):   # within ~30 kcal a day: good enough
                    break
        if best is None:
            raise ValueError(f"Couldn't fit a week of meals under {self.target} kcal a day. "
                             "Try a higher target, more repeats or fewer foods to avoid.")
        return self._in_learned_order(best)
