"""
Exercise: types of workout, how often, and the calories they burn.

Calories come from MET values (metabolic equivalents) in the Compendium of
Physical Activities (pacompendium.com). A MET of 6 means the activity burns
6 times your resting energy. Calories burned on top of rest:

    kcal = (MET - 1) x weight in kg x hours

(1 MET ~ 1 kcal per kg per hour. Resting energy is already in the BMR, so
1 MET is taken off to avoid counting it twice.)

Day-to-day activity outside exercise (desk job, on your feet...) is a
separate multiplier on the BMR, so the two aren't double counted either.
"""

# Activity -> {intensity label: (MET, Compendium code)}
EXERCISE_TYPES = {
    "Weight training": {
        "general (8-15 reps)": (3.5, "02054"),
        "vigorous (power lifting, body building)": (6.0, "02050"),
    },
    "Running": {
        "jogging, own pace": (7.5, "12020"),
        "12-minute mile (5 mph)": (8.5, "12030"),
        "10-minute mile (6 mph)": (9.3, "12050"),
        "8.5-minute mile (7 mph)": (11.0, "12070"),
    },
    "Cycling": {
        "leisure, 10-12 mph": (6.8, "01020"),
        "moderate, 12-14 mph": (8.0, "01030"),
        "exercise bike, moderate": (6.0, "01220"),
        "exercise bike, vigorous": (10.8, "01236"),
    },
    "Swimming": {
        "slow, recreational laps": (5.8, "18240"),
        "fast, vigorous laps": (9.8, "18230"),
    },
    "Walking": {
        "moderate pace": (3.8, "17190"),
        "brisk, for exercise": (4.8, "17200"),
        "hiking": (6.0, "17080"),
    },
    "HIIT": {
        "moderate": (7.0, "02210"),
        "vigorous (burpees, Tabata)": (11.0, "02214"),
    },
    "Circuit training": {
        "moderate": (5.0, "02035"),
        "vigorous": (7.5, "02040"),
    },
    "Elliptical": {
        "moderate": (5.0, "02048"),
        "vigorous": (9.0, "02049"),
    },
    "Rowing machine": {
        "moderate": (5.0, "02071"),
        "vigorous": (7.3, "02070"),
    },
    "Aerobics / dance class": {
        "low impact": (4.8, "02005"),
        "high impact": (8.0, "02006"),
    },
    "Yoga": {"hatha, general": (2.3, "02150")},
    "Pilates": {"general": (2.8, "02105")},
    "Team sports": {
        "soccer, casual": (7.0, "15610"),
        "basketball": (7.5, "15055"),
        "tennis": (6.8, "15675"),
    },
}

# Day-to-day activity outside planned exercise -> multiplier on BMR
LIFESTYLES = [
    ("Mostly sitting (desk job, studying)", 1.2),
    ("On my feet a lot (teaching, shop work)", 1.375),
    ("Physical job (building, warehouse, farming)", 1.55),
]

STRENGTH_TYPES = {"Weight training", "Circuit training"}

# Protein guidance (grams per kg of body weight per day)
PROTEIN_GENERAL = (0.8, 0.8)          # adult recommended dietary allowance
PROTEIN_ACTIVE = (1.4, 2.0)           # regular exercisers, esp. strength training (ISSN position stand)


class Exercise:
    """One kind of workout done regularly, e.g. weight training 3 times a week for 60 minutes."""

    MAX_SESSIONS = 14
    MAX_MINUTES = 300

    def __init__(self, kind, intensity, sessions_per_week, minutes):
        if kind not in EXERCISE_TYPES:
            raise ValueError(f"Unknown exercise: {kind}")
        if intensity not in EXERCISE_TYPES[kind]:
            raise ValueError(f"Unknown intensity for {kind}: {intensity}")
        if not 1 <= sessions_per_week <= self.MAX_SESSIONS:
            raise ValueError(f"Sessions a week must be 1-{self.MAX_SESSIONS}")
        if not 5 <= minutes <= self.MAX_MINUTES:
            raise ValueError(f"Minutes per session must be 5-{self.MAX_MINUTES}")
        self._kind = kind
        self._intensity = intensity
        self._sessions = int(sessions_per_week)
        self._minutes = int(minutes)

    kind = property(lambda self: self._kind)
    intensity = property(lambda self: self._intensity)
    sessions_per_week = property(lambda self: self._sessions)
    minutes = property(lambda self: self._minutes)

    @property
    def met(self):
        return EXERCISE_TYPES[self._kind][self._intensity][0]

    def kcal_per_session(self, weight_kg):
        """Calories burned on top of resting, for one session."""
        return round((self.met - 1) * weight_kg * self._minutes / 60)

    def kcal_per_week(self, weight_kg):
        return self.kcal_per_session(weight_kg) * self._sessions

    def describe(self, weight_kg=None):
        text = f"{self._kind} ({self._intensity}), {self._sessions}x a week, {self._minutes} min"
        if weight_kg:
            text += f" - about {self.kcal_per_session(weight_kg)} kcal each time"
        return text

    def to_dict(self):
        return {"kind": self._kind, "intensity": self._intensity,
                "sessions_per_week": self._sessions, "minutes": self._minutes}

    @classmethod
    def from_dict(cls, d):
        return cls(d["kind"], d["intensity"], d["sessions_per_week"], d["minutes"])


class ExerciseRoutine:
    """All the user's regular exercise, plus their day-to-day activity."""

    def __init__(self, lifestyle=LIFESTYLES[0][0], exercises=()):
        if lifestyle not in dict(LIFESTYLES):
            raise ValueError(f"Unknown lifestyle: {lifestyle}")
        self.lifestyle = lifestyle
        self._exercises = list(exercises)

    @property
    def exercises(self):
        return list(self._exercises)

    @property
    def lifestyle_factor(self):
        return dict(LIFESTYLES)[self.lifestyle]

    def add(self, exercise):
        self._exercises.append(exercise)

    def remove(self, index):
        del self._exercises[index]

    def kcal_per_week(self, weight_kg):
        return sum(e.kcal_per_week(weight_kg) for e in self._exercises)

    def kcal_per_day(self, weight_kg):
        """Exercise calories averaged over the week (you eat every day, not just on workout days)."""
        return round(self.kcal_per_week(weight_kg) / 7)

    def minutes_per_week(self):
        return sum(e.sessions_per_week * e.minutes for e in self._exercises)

    def strength_sessions(self):
        return sum(e.sessions_per_week for e in self._exercises if e.kind in STRENGTH_TYPES)

    def protein_range_g(self, weight_kg):
        """Suggested grams of protein a day: higher for regular strength training
        or 150+ minutes of exercise a week."""
        active = self.strength_sessions() >= 2 or self.minutes_per_week() >= 150
        low, high = PROTEIN_ACTIVE if active else PROTEIN_GENERAL
        return round(low * weight_kg), round(high * weight_kg)

    def to_dict(self):
        return {"lifestyle": self.lifestyle, "exercises": [e.to_dict() for e in self._exercises]}

    @classmethod
    def from_dict(cls, d):
        d = d or {}
        lifestyle = d.get("lifestyle", LIFESTYLES[0][0])
        if lifestyle not in dict(LIFESTYLES):
            lifestyle = LIFESTYLES[0][0]
        exercises = []
        for e in d.get("exercises", []):
            try:
                exercises.append(Exercise.from_dict(e))
            except (KeyError, ValueError):
                continue                                   # skip anything saved that's no longer valid
        return cls(lifestyle, exercises)
