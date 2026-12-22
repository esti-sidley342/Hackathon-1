"""
Meal ratings: the user scores the meals they ate, out of 5.

  1 = I don't want to have this again
  2 = let's wait a while before having this again
  3 = make this a once a month meal to keep things exciting
  4 = this is good, make it a regular
  5 = I love this and want it at least once a week

Saved to my_ratings.json. The Recommender (recommender.py) turns these into rules
for future suggestions, and learns which ingredients the user likes.
"""

from datetime import date

from tracking import JsonStore

RATING_SCALE = {
    1: "I don't want to have this again",
    2: "Let's wait a while before having this again",
    3: "Make this a once a month meal to keep things exciting",
    4: "This is good, make it a regular",
    5: "I love this and want it at least once a week",
}


class MealRatings(JsonStore):
    """One rating per recipe: [{"name", "stars", "date", "main_ingredients", "ingredients"}]."""

    def __init__(self, path):
        super().__init__(path)
        self._by_name = {e["name"]: e for e in self._entries}

    def rate(self, meal, stars, on=None):
        if stars not in RATING_SCALE:
            raise ValueError("A rating must be a whole number from 1 to 5")
        entry = {"name": meal["name"], "stars": stars, "date": (on or date.today()).isoformat(),
                 "main_ingredients": list(meal.get("main_ingredients", [])),
                 "ingredients": list(meal.get("ingredients", []))}
        self._entries = [e for e in self._entries if e["name"] != meal["name"]] + [entry]
        self._by_name[meal["name"]] = entry

    def stars(self, name):
        """The rating for a recipe name, or None if it hasn't been rated."""
        entry = self._by_name.get(name)
        return entry["stars"] if entry else None

    def names_with(self, stars):
        return [e["name"] for e in self._entries if e["stars"] == stars]

    def count_by_stars(self):
        return {s: len(self.names_with(s)) for s in RATING_SCALE}
