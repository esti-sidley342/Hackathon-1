"""
Saving and loading the accepted weekly plan (my_weekly_plan.json), so the
desktop app can show it again after it's closed: the week itself, the
shopping list ticks, and whether the meals went into the food history.

WeekStore keeps this week's plan and next week's (my_next_week.json) side by side.
Also keeps "today's meals" (my_today.json) - meals the user picked or planned
for one day outside a weekly plan.
"""

import json
import os
from datetime import date, timedelta

from models import Meal
from weekly_plan import DAYS, MAIN_MEALS, EveryDayDifferent, SomeRepeats, WeeklyPlan


def _schedule_to_dict(schedule):
    if isinstance(schedule, SomeRepeats):
        return {"type": "repeats", "counts": {t: schedule.distinct_meals(t) for t in MAIN_MEALS}}
    return {"type": "different"}


def _schedule_from_dict(d):
    if (d or {}).get("type") == "repeats":
        return SomeRepeats(d.get("counts"))
    return EveryDayDifferent()


class SavedWeek:
    """A weekly plan the user accepted, plus what they've done with it since."""

    def __init__(self, plan, start=None, diet="any", summary="", ticked=(), in_history=False):
        self.plan = plan
        self.start = start or date.today()
        self.diet = diet
        self.summary = summary
        self.ticked = set(ticked)          # shopping list items ticked off
        self.in_history = in_history

    # ---------- which day is today ----------
    def day_index(self, on=None):
        """0-6 for a day inside this week, else None."""
        i = ((on or date.today()) - self.start).days
        return i if 0 <= i < len(DAYS) else None

    def date_of(self, i):
        return self.start + timedelta(days=i)

    def day_name(self, i):
        return self.date_of(i).strftime("%A")

    @property
    def end(self):
        return self.date_of(len(DAYS) - 1)

    def is_current(self, on=None):
        """True until the week's last day has passed."""
        return (on or date.today()) <= self.end

    def add_to_history(self, history, source="weekly plan"):
        for i, day in enumerate(self.plan.days):
            history.add_meals(self.plan.day_meals(day), source, self.date_of(i))
        self.in_history = True

    def remove_from_history(self, history, first=None, source="weekly plan"):
        """Take this week's planned days (from `first`, default its start) out of the food history."""
        if self.in_history:
            history.remove_planned(source, max(first or self.start, self.start), self.end)

    # ---------- saving ----------
    def to_dict(self):
        recipes, days = {}, []
        for day in self.plan.days:
            for m in self.plan.day_meals(day):
                recipes[m["name"]] = dict(m)
            days.append({**{t: day[t]["name"] for t in MAIN_MEALS},
                         "snacks": [s["name"] for s in day["snacks"]]})
        return {"start": self.start.isoformat(), "target": self.plan.target,
                "people": self.plan.people, "kosher": self.plan.kosher, "diet": self.diet,
                "schedule": _schedule_to_dict(self.plan.schedule), "summary": self.summary,
                "ticked": sorted(self.ticked), "in_history": self.in_history,
                "recipes": recipes, "days": days}

    @classmethod
    def from_dict(cls, d):
        # One Meal object per recipe, so leftovers are the same object on consecutive days
        recipes = {name: Meal.create(m) for name, m in d["recipes"].items()}
        days = [{**{t: recipes[day[t]] for t in MAIN_MEALS},
                 "snacks": [recipes[s] for s in day["snacks"]]} for day in d["days"]]
        plan = WeeklyPlan(days, d["target"], _schedule_from_dict(d.get("schedule")),
                          kosher=d.get("kosher", False), people=d.get("people", 1))
        return cls(plan, date.fromisoformat(d["start"]), d.get("diet", "any"), d.get("summary", ""),
                   d.get("ticked", []), d.get("in_history", False))

    def save(self, path):
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load(cls, path):
        """The saved week, or None if there isn't one (or it can't be read)."""
        if not os.path.exists(path):
            return None
        try:
            with open(path, "r", encoding="utf-8") as f:
                return cls.from_dict(json.load(f))
        except (json.JSONDecodeError, OSError, KeyError, ValueError, TypeError):
            return None


class WeekStore:
    """This week's plan and, optionally, next week's - planned ahead without touching this one.

    When this week ends, next week's plan takes over by itself.
    """

    def __init__(self, current_path, next_path, today=None):
        self.current_path, self.next_path = current_path, next_path
        self.today = today or date.today()

    def _write(self, path, week):
        if week is None:
            if os.path.exists(path):
                os.remove(path)
        else:
            week.save(path)

    def current(self):
        """This week's plan, or None. Moves next week into place once it has started."""
        week, upcoming = SavedWeek.load(self.current_path), SavedWeek.load(self.next_path)
        if upcoming is not None and upcoming.start <= self.today:
            self._write(self.current_path, upcoming)
            self._write(self.next_path, None)
            return upcoming
        return week if week is not None and week.is_current(self.today) else None

    def upcoming(self):
        """Next week's plan, if one has been planned ahead."""
        self.current()                                 # moves it into place first if it has started
        return SavedWeek.load(self.next_path)

    def next_start(self):
        """The day after this week ends, or today if no week is planned."""
        week = self.current()
        return week.end + timedelta(days=1) if week else self.today

    def save(self, week):
        """Save changes (e.g. shopping list ticks) to whichever plan this is."""
        upcoming = SavedWeek.load(self.next_path)
        self._write(self.next_path if upcoming and upcoming.start == week.start else self.current_path, week)

    def accept_this_week(self, week, history=None, add_to_history=False):
        """`week` starts today and replaces this week. The old week's days from today on come out
        of the food history (earlier days were eaten, so they stay). A plan for next week moves
        on to start the day after the new week ends."""
        old, upcoming = self.current(), self.upcoming()
        # First take out everything that's moving: the old week from today on, and next week
        if history is not None:
            if old is not None:
                old.remove_from_history(history, first=self.today)
            if upcoming is not None:
                upcoming.remove_from_history(history)
        if add_to_history and history is not None:
            week.add_to_history(history)
        self._write(self.current_path, week)
        if upcoming is not None:
            upcoming.start = week.end + timedelta(days=1)
            if history is not None and upcoming.in_history:
                upcoming.add_to_history(history)          # back in, on its new dates
            self._write(self.next_path, upcoming)

    def accept_next_week(self, week, history=None, add_to_history=False):
        """`week` starts after this week ends, replacing any plan already made for next week."""
        week.start = self.next_start()
        old = self.upcoming()
        if old is not None and history is not None:
            old.remove_from_history(history)
        if add_to_history and history is not None:
            week.add_to_history(history)
        self._write(self.next_path, week)


class TodayMeals:
    """Meals picked for one day (from Find meals or 'Plan just today')."""

    def __init__(self, path, today=None):
        self.path = path
        self.today = today or date.today()
        self._meals = []
        if os.path.exists(path):
            try:
                with open(path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                if data.get("date") == self.today.isoformat():   # yesterday's list is cleared
                    self._meals = [Meal.create(m) for m in data.get("meals", [])]
            except (json.JSONDecodeError, OSError, ValueError, AttributeError):
                self._meals = []

    @property
    def meals(self):
        return list(self._meals)

    def add(self, meal):
        self._meals.append(meal)

    def remove(self, index):
        del self._meals[index]

    def replace(self, meals):
        self._meals = list(meals)

    def total(self, field="calories"):
        return sum(m.get(field, 0) for m in self._meals)

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump({"date": self.today.isoformat(), "meals": [dict(m) for m in self._meals]}, f, indent=2)

    def __len__(self):
        return len(self._meals)
