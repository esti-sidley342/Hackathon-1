"""
Meal classes.

Meal is the base class; Breakfast, Lunch, Dinner and Snack inherit from it and
each set their own rules (inheritance + polymorphism):
  - ideal_share: the part of the day's calories this meal usually takes
  - max_share:   the most of the day's calories one meal of this type may take
  - tip():       a short, meal-specific tip shown with suggestions

Meal also inherits from dict, so the rest of the app can keep reading meals as
meal["name"], meal["calories"]... while getting the class behaviour on top.
Use Meal.create(data) to get the right subclass for a meal's type.
"""


class Meal(dict):
    meal_type = None
    label = "Meal"
    ideal_share = 0.25
    max_share = 1.0
    _registry = {}

    def __init_subclass__(cls, **kwargs):
        """Every subclass registers itself under its meal type, so create() can find it."""
        super().__init_subclass__(**kwargs)
        if cls.meal_type:
            Meal._registry[cls.meal_type] = cls

    def __init__(self, data=None, **fields):
        super().__init__(data or {}, **fields)
        if self.meal_type:
            self["type"] = self.meal_type
        for key, default in (("tags", []), ("ingredients", []), ("protein", 0), ("calories", 0)):
            self.setdefault(key, default)
        if not self.get("name"):
            raise ValueError("A meal needs a name")
        if self["calories"] < 0:
            raise ValueError("Calories can't be negative")

    @classmethod
    def create(cls, data):
        """Make a Breakfast / Lunch / Dinner / Snack from a dict, by its "type"."""
        if isinstance(data, Meal):
            return data
        meal_class = cls._registry.get(data.get("type"))
        if meal_class is None:
            raise ValueError(f"Unknown meal type: {data.get('type')!r}")
        return meal_class(data)

    @classmethod
    def class_for(cls, meal_type):
        return cls._registry[meal_type]

    # ---------- handy read-only properties ----------
    @property
    def name(self):
        return self["name"]

    @property
    def calories(self):
        return self["calories"]

    @property
    def protein(self):
        return self.get("protein", 0)

    @property
    def protein_per_100kcal(self):
        return round(self.protein / self.calories * 100, 1) if self.calories else 0.0

    # ---------- behaviour that subclasses change ----------
    def calorie_limit(self, daily_target):
        """The most calories this meal should have on a day with this target."""
        return daily_target * self.max_share

    def fits(self, daily_target):
        return self.calories <= self.calorie_limit(daily_target)

    def tip(self):
        return ""

    def describe(self):
        text = f"{self.label}: {self.name} - {self.calories} kcal, {self.protein} g protein"
        tip = self.tip()
        return f"{text} ({tip})" if tip else text

    def __repr__(self):
        return f"{type(self).__name__}({self.name!r}, {self.calories} kcal)"


class Breakfast(Meal):
    meal_type = "breakfast"
    label = "Breakfast"
    ideal_share = 0.25
    max_share = 0.35

    def tip(self):
        minutes = self.get("minutes", 0)
        if minutes and minutes <= 15:
            return "quick - ready in 15 minutes or less"
        if self.protein_per_100kcal >= 6:
            return "high-protein start to keep you full"
        return ""


class Lunch(Meal):
    meal_type = "lunch"
    label = "Lunch"
    ideal_share = 0.35
    max_share = 0.45

    def tip(self):
        minutes = self.get("minutes", 0)
        if minutes and minutes > 60:
            return "takes a while - make it ahead"
        return "easy to pack" if minutes and minutes <= 30 else ""


class Dinner(Meal):
    meal_type = "dinner"
    label = "Dinner"
    ideal_share = 0.30
    max_share = 0.45

    def tip(self):
        minutes = self.get("minutes", 0)
        if minutes and minutes >= 90:
            return "slow cook - good for a weekend"
        if self.protein_per_100kcal >= 8:
            return "protein-rich"
        return ""


class Snack(Meal):
    meal_type = "snack"
    label = "Snack"
    ideal_share = 0.10
    max_share = 0.25

    def tip(self):
        return "light bite" if self.calories <= 120 else ""


MEAL_CLASSES = {t: Meal.class_for(t) for t in ("breakfast", "lunch", "dinner", "snack")}
