"""
Recommender: decides which meals to suggest and how often, by combining

  - FoodPreferences - favourite foods (picked more) and foods to avoid (never)
  - MealRatings     - the user's 1-5 ratings of meals they've eaten
  - FoodHistory     - when each meal was last eaten (for "wait a while" rules)

Rating rules:
  1  never suggested again
  2  held back for 8 weeks after it was last eaten
  3  held back for 4 weeks, then suggested more often (about once a month)
  4  suggested more often
  5  put in every weekly plan (if it fits the day's calories and diet)

Learning for meals that haven't been rated yet: every rating says something
about the ingredients in that meal. Ingredients and ingredient groups from
highly rated meals make new meals that contain them more likely, and ones from
low-rated meals make them less likely.

The Recommender has the same methods as FoodPreferences (allows, weight,
favourite_matches, filter_meals, is_empty), so the planners can use either
one (polymorphism).
"""

from collections import defaultdict
from datetime import date, timedelta

from preferences import FoodPreferences
from shopping_list import BASICS, normalise

COOLDOWN_WEEKS = {2: 8, 3: 4}
RATING_WEIGHT = {2: 1.0, 3: 3.0, 4: 4.0, 5: 6.0}
LEARNING_STRENGTH = 1.0      # how much ingredient tastes move new meals (2 ** score)
MAX_TASTE_SCORE = 1.3        # caps the boost at about 2.5x and the cut at 0.5x


class Recommender:
    def __init__(self, preferences=None, ratings=None, history=None, today=None, cooldowns=True):
        """cooldowns=False ignores the 'wait a while' rules (e.g. when searching)."""
        self.preferences = preferences or FoodPreferences()
        self.ratings = ratings
        self.today = today or date.today()
        self.cooldowns = cooldowns
        self._last_eaten = self._last_eaten_dates(history)
        self._token_cache = {}
        self._taste_counts = {}
        self._taste = self._learn_tastes()

    # ---------- learning ----------
    @staticmethod
    def _last_eaten_dates(history):
        last = {}
        for e in (history.entries if history else []):
            last[e["name"]] = max(last.get(e["name"], ""), e["date"])
        return {name: date.fromisoformat(d) for name, d in last.items()}

    @staticmethod
    def _tokens(meal_or_entry):
        """What a meal is 'made of' for learning: its ingredient groups and ingredients."""
        groups = {f"group:{g}" for g in meal_or_entry.get("main_ingredients", [])}
        names = {n for i in meal_or_entry.get("ingredients", []) for n in normalise(i)
                 if n not in BASICS}
        return groups | names

    def _meal_tokens(self, meal):
        key = id(meal)
        if key not in self._token_cache:
            self._token_cache[key] = self._tokens(meal)
        return self._token_cache[key]

    def _learn_tastes(self):
        """Score each ingredient from -1 (disliked) to +1 (loved), from the ratings.
        Scores are shrunk towards 0 when there are only a few ratings to go on."""
        if not self.ratings or len(self.ratings) == 0:
            return {}
        totals, counts = defaultdict(float), defaultdict(int)
        for e in self.ratings.entries:
            score = (e["stars"] - 3) / 2              # 1 -> -1, 3 -> 0, 5 -> +1
            for token in self._tokens(e):
                totals[token] += score
                counts[token] += 1
        self._taste_counts = dict(counts)
        return {t: totals[t] / (counts[t] + 1) for t in totals}

    def taste_score(self, meal):
        """Average learned score of the meal's ingredients (0 = no opinion yet)."""
        if not self._taste:
            return 0.0
        scores = [self._taste[t] for t in self._meal_tokens(meal) if t in self._taste]
        if not scores:
            return 0.0
        return max(-MAX_TASTE_SCORE, min(MAX_TASTE_SCORE, sum(scores) / len(scores) * 2))

    def top_tastes(self, n=5):
        """(liked, disliked) ingredient lists, for showing the user what's been learned.
        Only ingredients seen in at least 2 rated meals, so one-offs don't show."""
        seen_twice = {t: s for t, s in self._taste.items() if self._taste_counts.get(t, 0) >= 2}
        ranked = sorted(seen_twice.items(), key=lambda kv: kv[1], reverse=True)
        def pick(items):
            names, seen = [], set()
            for token, _ in items:
                name = token.replace("group:", "")
                if name.lower() not in seen:          # "Eggs" group and "eggs" once only
                    seen.add(name.lower())
                    names.append(name)
            return names[:n]
        liked = pick([(t, s) for t, s in ranked if s > 0.2])
        disliked = pick([(t, s) for t, s in reversed(ranked) if s < -0.2])
        return liked, disliked

    # ---------- rules ----------
    def stars(self, meal):
        return self.ratings.stars(meal["name"]) if self.ratings else None

    def weeks_since_eaten(self, meal):
        last = self._last_eaten.get(meal["name"])
        return None if last is None else (self.today - last).days / 7

    def on_cooldown(self, meal):
        weeks = COOLDOWN_WEEKS.get(self.stars(meal))
        if not weeks or not self.cooldowns:
            return False
        since = self.weeks_since_eaten(meal)
        return since is not None and since < weeks

    def allows(self, meal):
        if not self.preferences.allows(meal):
            return False
        if self.stars(meal) == 1:
            return False
        return not self.on_cooldown(meal)

    def weight(self, meal):
        """How likely this meal is to be picked, relative to an ordinary meal (1)."""
        stars = self.stars(meal)
        base = self.preferences.weight(meal)
        if stars is not None:
            return base * RATING_WEIGHT.get(stars, 1.0)
        return base * 2 ** (LEARNING_STRENGTH * self.taste_score(meal))

    def must_include(self, meal):
        """5-star meals go in every weekly plan."""
        return self.stars(meal) == 5

    def favourite_matches(self, meal):
        matches = self.preferences.favourite_matches(meal)
        stars = self.stars(meal)
        if stars and stars >= 4:
            matches = matches + [f"you rated it {stars}/5"]
        elif stars is None and self.taste_score(meal) > 0.5:
            matches = matches + ["has ingredients you've rated highly"]
        return matches

    def filter_meals(self, meals):
        return [m for m in meals if self.allows(m)]

    @property
    def is_empty(self):
        return self.preferences.is_empty and not (self.ratings and len(self.ratings))
