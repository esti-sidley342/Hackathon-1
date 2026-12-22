"""
Food preferences: favourite foods and foods to avoid.

The user can pick main-ingredient groups from a list (chicken, rice, nuts...)
and/or type any other foods as free text (e.g. "cilantro, olives").

- Foods to avoid are removed from every search and meal plan.
- Foods you love ("favourites") are shown first and picked much more often.
- Foods you like are picked a little more often.
"""

from functools import reduce

from ingredients import INGREDIENT_GROUPS, find_main_ingredients, word_regex


class FoodPreferences:
    """Stores a user's favourite and avoided foods and checks meals against them.

    The lists are kept private (encapsulation): they can only be changed
    through the methods below, which validate and tidy what's added.
    """

    FAVOURITE_WEIGHT = 5   # a meal with a food you love is this many times more likely in plans
    LIKE_WEIGHT = 2        # ...and one with a food you like, this many times

    def __init__(self, favourite_groups=None, avoid_groups=None,
                 favourite_words=None, avoid_words=None, like_groups=None):
        self._favourite_groups = set()
        self._like_groups = set()
        self._avoid_groups = set()
        self._favourite_words = set()
        self._avoid_words = set()
        self.add_favourite_groups(favourite_groups or [])
        self.add_avoid_groups(avoid_groups or [])
        self.add_favourite_words(favourite_words or [])
        self.add_avoid_words(avoid_words or [])
        self.add_like_groups(like_groups or [])

    # ---------- read-only views ----------
    @property
    def favourite_groups(self):
        return sorted(self._favourite_groups)

    @property
    def like_groups(self):
        return sorted(self._like_groups)

    @property
    def avoid_groups(self):
        return sorted(self._avoid_groups)

    @property
    def favourite_words(self):
        return sorted(self._favourite_words)

    @property
    def avoid_words(self):
        return sorted(self._avoid_words)

    @property
    def is_empty(self):
        return not (self._favourite_groups or self._like_groups or self._avoid_groups
                    or self._favourite_words or self._avoid_words)

    # ---------- changing preferences (with validation) ----------
    @staticmethod
    def _valid_groups(groups):
        unknown = [g for g in groups if g not in INGREDIENT_GROUPS]
        if unknown:
            raise ValueError(f"Unknown ingredient group(s): {', '.join(unknown)}")
        return set(groups)

    @staticmethod
    def _clean_words(words):
        """Split free text on commas, trim and lowercase, drop blanks."""
        if isinstance(words, str):
            words = words.split(",")
        return set(filter(None, map(lambda w: w.strip().lower(), words)))

    def add_favourite_groups(self, groups):
        groups = self._valid_groups(groups)
        self._favourite_groups |= groups
        self._avoid_groups -= groups          # only one choice per food
        self._like_groups -= groups

    def add_like_groups(self, groups):
        groups = self._valid_groups(groups)
        self._like_groups |= groups
        self._favourite_groups -= groups
        self._avoid_groups -= groups

    def add_avoid_groups(self, groups):
        groups = self._valid_groups(groups)
        self._avoid_groups |= groups
        self._favourite_groups -= groups
        self._like_groups -= groups

    def add_favourite_words(self, words):
        words = self._clean_words(words)
        self._favourite_words |= words
        self._avoid_words -= words

    def add_avoid_words(self, words):
        words = self._clean_words(words)
        self._avoid_words |= words
        self._favourite_words -= words

    def clear(self):
        self._favourite_groups.clear()
        self._like_groups.clear()
        self._avoid_groups.clear()
        self._favourite_words.clear()
        self._avoid_words.clear()

    # ---------- checking meals ----------
    @staticmethod
    def _meal_groups(meal):
        if "main_ingredients" not in meal:
            meal["main_ingredients"] = find_main_ingredients(meal.get("ingredients", []))
        return meal["main_ingredients"]

    @staticmethod
    def _meal_text(meal):
        return " | ".join([meal["name"]] + meal.get("ingredients", [])).lower()

    def _matching_words(self, meal, words):
        text = self._meal_text(meal)
        return list(filter(lambda w: word_regex(w).search(text), words))

    def allows(self, meal):
        """False if the meal contains anything the user wants to avoid."""
        if self._avoid_groups & set(self._meal_groups(meal)):
            return False
        return not self._matching_words(meal, self._avoid_words)

    def favourite_matches(self, meal):
        """The user's favourites found in this meal."""
        groups = sorted(self._favourite_groups & set(self._meal_groups(meal)))
        return groups + self._matching_words(meal, self._favourite_words)

    def like_matches(self, meal):
        """Foods the user likes (not loves) found in this meal."""
        return sorted(self._like_groups & set(self._meal_groups(meal)))

    def weight(self, meal):
        """How strongly to prefer this meal when picking at random."""
        if self.favourite_matches(meal):
            return self.FAVOURITE_WEIGHT
        return self.LIKE_WEIGHT if self.like_matches(meal) else 1

    def filter_meals(self, meals):
        return list(filter(self.allows, meals))

    # ---------- saving / showing ----------
    def to_dict(self):
        return {"favourite_groups": self.favourite_groups, "like_groups": self.like_groups,
                "avoid_groups": self.avoid_groups,
                "favourite_words": self.favourite_words, "avoid_words": self.avoid_words}

    @classmethod
    def from_dict(cls, data):
        data = data or {}
        valid = lambda groups: [g for g in groups if g in INGREDIENT_GROUPS]
        return cls(valid(data.get("favourite_groups", [])), valid(data.get("avoid_groups", [])),
                   data.get("favourite_words", []), data.get("avoid_words", []),
                   valid(data.get("like_groups", [])))

    def describe(self):
        join = lambda items: ", ".join(items) if items else "none"
        favourites = reduce(lambda acc, items: acc + items,
                            [self.favourite_groups, self.favourite_words], [])
        avoid = reduce(lambda acc, items: acc + items, [self.avoid_groups, self.avoid_words], [])
        return (f"Love:   {join(favourites)}\nLike:   {join(self.like_groups)}\n"
                f"Avoid:  {join(avoid)}")

    def __repr__(self):
        return f"FoodPreferences({self.to_dict()})"
