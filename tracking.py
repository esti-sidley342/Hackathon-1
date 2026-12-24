"""
Tracking over time: the user's weekly weight and the meals they've eaten.

- WeightLog   - weight entries (one per date), saved to my_weight_log.json
- FoodHistory - meals from the day and weekly plans the user chose to keep,
                saved to my_food_history.json

Both share the JSON saving/loading from the JsonStore base class (inheritance),
and keep their entries private - they're changed only through methods that
check the data (encapsulation).
"""

import json
import os
from collections import Counter
from datetime import date

from shopping_list import BASICS, normalise


class JsonStore:
    """Base class: a list of entries saved to a JSON file."""

    def __init__(self, path):
        self.path = path
        self._entries = self._load()

    def _load(self):
        if not os.path.exists(self.path):
            return []
        try:
            with open(self.path, "r", encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except (json.JSONDecodeError, OSError):
            return []

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self._entries, f, indent=2)

    @property
    def entries(self):
        return [dict(e) for e in self._entries]      # copies - can't change the log by accident

    def __len__(self):
        return len(self._entries)


class WeightLog(JsonStore):
    """Weekly weights: [{"date": "2026-12-22", "weight_kg": 68.4}, ...] in date order."""

    MIN_KG, MAX_KG = 30, 300

    def add(self, weight_kg, on=None):
        """Add a weight for a date (default today). A second entry on the same date replaces it."""
        if not self.MIN_KG <= weight_kg <= self.MAX_KG:
            raise ValueError(f"Weight must be between {self.MIN_KG} and {self.MAX_KG} kg")
        on = (on or date.today()).isoformat()
        self._entries = [e for e in self._entries if e["date"] != on]
        self._entries.append({"date": on, "weight_kg": round(float(weight_kg), 1)})
        self._entries.sort(key=lambda e: e["date"])

    def remove(self, on):
        self._entries = [e for e in self._entries if e["date"] != on]

    def latest(self):
        return self._entries[-1] if self._entries else None

    def change(self):
        """kg gained (+) or lost (-) since the first entry."""
        if len(self._entries) < 2:
            return 0.0
        return round(self._entries[-1]["weight_kg"] - self._entries[0]["weight_kg"], 1)


class FoodHistory(JsonStore):
    """Every meal the user has eaten from a saved plan (repeats counted each time)."""

    def add_meals(self, meals, source, on=None):
        on = (on or date.today()).isoformat()
        for m in meals:
            self._entries.append({
                "date": on, "source": source, "name": m["name"], "type": m.get("type", ""),
                "calories": m.get("calories", 0), "protein": m.get("protein", 0),
                "main_ingredients": list(m.get("main_ingredients", [])),
                "ingredients": list(m.get("ingredients", [])),
            })

    def remove_planned(self, source, first, last):
        """Remove entries from `source` dated first..last (dates, inclusive), e.g. the
        not-yet-eaten days of a weekly plan that's being replaced. Returns how many."""
        first, last = first.isoformat(), last.isoformat()
        keep = [e for e in self._entries
                if not (e.get("source") == source and first <= e["date"] <= last)]
        removed = len(self._entries) - len(keep)
        self._entries = keep
        return removed

    def top_recipes(self, n=10):
        return Counter(e["name"] for e in self._entries).most_common(n)

    def top_groups(self, n=10):
        return Counter(g for e in self._entries for g in e["main_ingredients"]).most_common(n)

    def top_ingredients(self, n=10):
        """Most-eaten ingredients, ignoring basics like salt and oil."""
        counts = Counter()
        for e in self._entries:
            names = {name for i in e["ingredients"] for name in normalise(i)}
            counts.update(name for name in names if name not in BASICS)
        return counts.most_common(n)
