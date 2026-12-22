"""
Sequential patterns and popularity learned from real Food.com users
(made by prepare_patterns.py).

Patterns gives the recommender three things:
  - popularity_factor(): popular, well-rated recipes are suggested a bit more
                         when the user hasn't rated them themselves
  - made_next():         "people who made A often made B next"
  - order():             puts a week's recipes in an order that follows real
                         day-to-day patterns between ingredient groups, while
                         avoiding the same main ingredient two days running
"""

import csv
import math
import os
from collections import defaultdict
from itertools import permutations

SAME_GROUP_PENALTY = 0.6     # discourage e.g. chicken two days in a row


class Patterns:
    def __init__(self, data_dir):
        self._stats = {}                       # recipe id -> (n_reviews, avg_rating)
        self._next = defaultdict(dict)         # recipe name -> {next recipe name: count}
        self._lift = {}                        # (from group, to group) -> lift
        self._load(data_dir)

    @classmethod
    def load(cls, data_dir):
        """A Patterns object, or None if prepare_patterns.py hasn't been run."""
        needed = ["recipe_stats.csv", "recipe_next.csv", "group_transitions.csv"]
        if not all(os.path.exists(os.path.join(data_dir, f)) for f in needed):
            return None
        return cls(data_dir)

    def _load(self, data_dir):
        def rows(name):
            with open(os.path.join(data_dir, name), newline="", encoding="utf-8") as f:
                yield from csv.DictReader(f)

        for r in rows("recipe_stats.csv"):
            avg = float(r["avg_rating"]) if r["avg_rating"] else None
            self._stats[int(r["id"])] = (int(r["n_reviews"]), avg)
        for r in rows("recipe_next.csv"):
            self._next[r["name"]][r["next_name"]] = int(r["count"])
        for r in rows("group_transitions.csv"):
            self._lift[(r["from_group"], r["to_group"])] = float(r["lift"])

    # ---------- popularity ----------
    def popularity(self, meal):
        """(number of reviews, average rating or None) on Food.com."""
        return self._stats.get(meal.get("id"), (0, None))

    def popularity_factor(self, meal):
        """Between about 0.6 and 1.4: well-rated recipes with many reviews are picked a bit
        more; badly rated ones a bit less. No reviews -> 1 (no effect)."""
        n, avg = self.popularity(meal)
        if n == 0:
            return 1.0
        reach = min(math.log1p(n), 4) / 4                  # 0..1, levels off at ~55 reviews
        quality = 0.0 if avg is None else max(-1.0, min(1.0, (avg - 3) / 2))
        return 2 ** (reach * (0.4 * quality + 0.1))

    # ---------- "made next" ----------
    def made_next(self, name):
        """Recipes people often made after this one, most common first."""
        followers = self._next.get(name, {})
        return sorted(followers, key=followers.get, reverse=True)

    # ---------- ordering a week ----------
    def transition_score(self, before, after):
        """How natural it is to have `after` the day after `before` (1 = neutral)."""
        a, b = set(before.get("main_ingredients", [])), set(after.get("main_ingredients", []))
        lifts = [self._lift.get((x, y), 1.0) for x in a for y in b if x != y]
        score = sum(lifts) / len(lifts) if lifts else 1.0
        return score * (SAME_GROUP_PENALTY if a & b else 1.0)

    def order(self, recipes):
        """Put recipes in the order with the best total day-to-day transition score.
        A week has at most 7 recipes per meal type, so trying every order is quick."""
        if len(recipes) < 3:
            return list(recipes)
        score = lambda seq: sum(self.transition_score(x, y) for x, y in zip(seq, seq[1:]))
        return list(max(permutations(recipes), key=score))
