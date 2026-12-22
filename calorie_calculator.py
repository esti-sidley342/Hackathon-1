"""
Daily calorie calculator (backend logic for meal_planner.py).

Step 1  - estimate_maintenance(): from gender, height, weight, age and activity,
          work out the calories that keep the user's weight the same.
Step 2  - calculate_goal_target(): adjust for the user's goal (lose weight,
          maintain, or bulk up) and keep the result within safety limits.

The equation is Mifflin-St Jeor, the one most often used by dietitians.
All numbers are estimates for healthy adults, not medical advice.
"""

# ----------------------------------------------------------------------
# Settings
# ----------------------------------------------------------------------
ACTIVITY_LEVELS = [
    ("Sedentary (little or no exercise)", 1.2),
    ("Lightly active (exercise 1-3 days a week)", 1.375),
    ("Moderately active (exercise 3-5 days a week)", 1.55),
    ("Very active (exercise 6-7 days a week)", 1.725),
    ("Extra active (physical job plus training)", 1.9),
]

# Goal -> list of (pace label, daily calorie change)
GOAL_PACES = {
    "lose": [
        ("Slow (about 0.25 kg a week)", -250),
        ("Steady (about 0.5 kg a week)", -500),
        ("Fast (about 0.75 kg a week)", -750),
    ],
    "maintain": [
        ("Keep my weight the same", 0),
    ],
    "bulk": [
        ("Lean bulk (about 0.25 kg a week)", 250),
        ("Standard bulk (about 0.5 kg a week)", 500),
    ],
}
GOAL_LABELS = {
    "lose": "Lose weight",
    "maintain": "Maintain my weight",
    "bulk": "Bulk up (gain weight / muscle)",
}

# --- Safety limits ---
# Never go below these, whatever the formula says
ABSOLUTE_MIN_CALORIES = {"male": 1500, "female": 1200}
# A deficit bigger than 25% of maintenance risks muscle loss and fatigue
MAX_DEFICIT_SHARE = 0.25
# A surplus over 500 kcal, or over 20% of maintenance, mostly adds fat
MAX_SURPLUS_KCAL = 500
MAX_SURPLUS_SHARE = 0.20
# BMI checks
UNDERWEIGHT_BMI = 18.5
OBESE_BMI = 30

KCAL_PER_KG = 7700      # roughly the energy in 1 kg of body fat

# How the daily target is split across meals
MEAL_SPLIT = {"breakfast": 0.25, "lunch": 0.35, "dinner": 0.30, "snack": 0.10}


# ----------------------------------------------------------------------
# Calculations
# ----------------------------------------------------------------------
def calculate_bmr(gender, weight_kg, height_cm, age):
    """Calories burned at rest (basal metabolic rate), Mifflin-St Jeor."""
    if gender not in ("male", "female"):
        raise ValueError("gender must be 'male' or 'female'")
    base = 10 * weight_kg + 6.25 * height_cm - 5 * age
    return base + 5 if gender == "male" else base - 161


def calculate_bmi(weight_kg, height_cm):
    return weight_kg / (height_cm / 100) ** 2


def estimate_maintenance(gender, weight_kg, height_cm, age, activity_factor, exercise_kcal_per_day=0):
    """Step 1: calories a day to keep the current weight.
    activity_factor covers day-to-day activity; exercise_kcal_per_day adds planned
    exercise on top (see exercise.py). With the old all-in-one activity levels,
    leave exercise_kcal_per_day at 0."""
    bmr = calculate_bmr(gender, weight_kg, height_cm, age)
    return {
        "bmr": round(bmr),
        "exercise": round(exercise_kcal_per_day),
        "maintenance": int(round(bmr * activity_factor + exercise_kcal_per_day, -1)),
        "bmi": round(calculate_bmi(weight_kg, height_cm), 1),
    }


def estimate_maintenance_with_routine(gender, weight_kg, height_cm, age, routine):
    """Step 1 using an ExerciseRoutine: day-to-day activity plus each type of exercise."""
    return estimate_maintenance(gender, weight_kg, height_cm, age, routine.lifestyle_factor,
                                routine.kcal_per_day(weight_kg))


def safety_limits(gender, maintenance):
    """The lowest and highest daily calories this app will recommend."""
    minimum = max(ABSOLUTE_MIN_CALORIES[gender], maintenance * (1 - MAX_DEFICIT_SHARE))
    maximum = maintenance + min(MAX_SURPLUS_KCAL, maintenance * MAX_SURPLUS_SHARE)
    # If the absolute minimum is above maintenance (very small, inactive
    # people), maintenance itself is the safe minimum - never force a surplus
    minimum = min(minimum, maintenance)
    return int(round(minimum, -1)), int(round(maximum, -1))


def goal_allowed(goal, bmi):
    """Returns (allowed, message). Blocks weight loss for underweight users."""
    if goal == "lose" and bmi < UNDERWEIGHT_BMI:
        return False, (f"Your BMI is {bmi}, which is below {UNDERWEIGHT_BMI} (underweight). "
                       "Losing weight isn't recommended - please choose maintain or bulk up, "
                       "and consider talking to a doctor or dietitian.")
    if goal == "bulk" and bmi >= OBESE_BMI:
        return True, (f"Note: your BMI is {bmi}. Gaining weight may not be advisable - "
                      "consider a lean bulk or talking to a doctor or dietitian.")
    return True, ""


def calculate_goal_target(gender, maintenance, bmi, goal, change):
    """
    Step 2: daily target for a goal, kept within the safety limits.
    `change` is the daily calorie change for the chosen pace (e.g. -500).
    Returns a dict with the target and any safety notes.
    """
    allowed, message = goal_allowed(goal, bmi)
    if not allowed:
        raise ValueError(message)

    minimum, maximum = safety_limits(gender, maintenance)
    requested = maintenance + change
    target = int(round(min(max(requested, minimum), maximum), -1))

    notes = [message] if message else []
    if target > requested:
        notes.append(f"Raised to the safe minimum of {minimum} kcal a day "
                     f"(you asked for {requested}).")
    elif target < requested:
        notes.append(f"Lowered to the safe maximum of {maximum} kcal a day "
                     f"(you asked for {requested}).")

    daily_change = target - maintenance
    return {
        "target": target,
        "minimum": minimum,
        "maximum": maximum,
        "daily_change": daily_change,
        "weekly_change_kg": round(daily_change * 7 / KCAL_PER_KG, 2),
        "notes": notes,
    }


def meal_limits(daily_target):
    """Split a daily target into a calorie limit for each meal type."""
    return {t: int(round(daily_target * share, -1)) for t, share in MEAL_SPLIT.items()}
