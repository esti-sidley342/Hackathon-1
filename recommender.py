"""
Recommender: decides which meals to suggest and how often, by combining

  - FoodPreferences - favourite foods (picked more) and foods to avoid (never)
  - MealRatings     - the user's 1-5 ratings of meals they've eaten
  - FoodHistory     - when each meal was last eaten (for "wait a while" rules)
  - Patterns        - popularity and "made next" patterns from real Food.com users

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
MADE_NEXT_BOOST = 2.0        # recipes real users often made right after one you just ate
LEARNING_STRENGTH = 1.0      # how much ingredient tastes move new meals (2 ** score)
MAX_TASTE_SCORE = 1.3        # caps the boost at about 2.5x and the cut at 0.5x


class Recommender:
    def __init__(self, preferences=None, ratings=None, history=None, today=None, cooldowns=True,
                 patterns=None):
        """cooldowns=False ignores the 'wait a while' rules (e.g. when searching).
        patterns: a Patterns object learned from Food.com users (optional)."""
        self.preferences = preferences or FoodPreferences()
        self.ratings = ratings
        self.patterns = patterns
        self.today = today or date.today()
        self.cooldowns = cooldowns
        self._last_eaten = self._last_eaten_dates(history)
        self._made_next = self._made_next_after_recent()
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

    def _made_next_after_recent(self, days=14):
        """{recipe: recent meal} for recipes Food.com users often made right after
        something this user ate in the last two weeks."""
        if not self.patterns:
            return {}
        cutoff = self.today - timedelta(days=days)
        recent = sorted((d, n) for n, d in self._last_eaten.items() if cutoff <= d <= self.today)
        follows = {}
        for _, name in reversed(recent):                     # most recent meal wins
            for nxt in self.patterns.made_next(name):
                follows.setdefault(nxt, name)
        return follows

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
        # Highest score first; on a tie, groups ("Beef") before ingredients ("beef")
        ranked = sorted(seen_twice.items(), key=lambda kv: (kv[1], kv[0].startswith("group:"), kv[0]),
                        reverse=True)
        def pick(items):
            names, seen = [], set()
            for token, _ in items:
                name = token.replace("group:", "")
                if name.lower() not in seen:          # "Eggs" group and "eggs" once only
                    seen.add(name.lower())
                    names.append(name)
            return names[:n]
        liked = pick([(t, s) for t, s in ranked if s > 0.2])
        lowest_first = sorted(seen_twice.items(),
                              key=lambda kv: (kv[1], not kv[0].startswith("group:"), kv[0]))
        disliked = pick([(t, s) for t, s in lowest_first if s < -0.2])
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
        weight = base * 2 ** (LEARNING_STRENGTH * self.taste_score(meal))
        if self.patterns:
            weight *= self.patterns.popularity_factor(meal)
            if meal["name"] in self._made_next:
                weight *= MADE_NEXT_BOOST
        return weight

    def reason(self, meal):
        """A short, personal reason this meal was suggested (or "" if nothing special)."""
        stars = self.stars(meal)
        if stars == 5:
            return "one of your 5-star favourites"
        if stars == 4:
            return "a regular you rated 4/5"
        if stars == 3:
            return "your once-a-month treat"
        matches = self.preferences.favourite_matches(meal)
        if matches:
            return f"has your favourite {matches[0].lower()}"
        liked = self.preferences.like_matches(meal) if hasattr(self.preferences, "like_matches") else []
        if liked:
            return f"has {liked[0].lower()}, which you like"
        if meal["name"] in self._made_next:
            return f"Food.com cooks often make this after {self._made_next[meal['name']]}"
        if self.taste_score(meal) > 0.5:
            liked = [t.replace("group:", "") for t in self._meal_tokens(meal)
                     if self._taste.get(t, 0) > 0.2]
            if liked:
                return f"new for you, with {', '.join(sorted(liked)[:2])} from meals you rated highly"
        if self.patterns:
            n, avg = self.patterns.popularity(meal)
            if n >= 20 and avg and avg >= 4.5:
                return f"a Food.com favourite ({avg:.1f} stars from {n} reviews)"
        return ""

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
        elif stars is None and meal["name"] in self._made_next:
            matches = matches + [f"often made after {self._made_next[meal['name']]}"]
        return matches

    def filter_meals(self, meals):
        return [m for m in meals if self.allows(m)]

    @property
    def is_empty(self):
        return self.preferences.is_empty and not (self.ratings and len(self.ratings))
