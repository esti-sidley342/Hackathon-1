"""
Height and weight units: metric (cm, kg) or imperial (feet and inches, stone and pounds).

Everything is stored and calculated in cm and kg; these helpers only convert what
the user types and what the app shows.
"""

CM_PER_INCH = 2.54
KG_PER_LB = 0.45359237
HEIGHT_UNITS = {"cm": "cm", "ft": "ft in"}       # saved value -> label on the switch
WEIGHT_UNITS = {"kg": "kg", "st": "st lb"}


def cm_to_ft_in(cm):
    """170 -> (5, 6.9): feet and inches, inches to 1 decimal."""
    total = cm / CM_PER_INCH
    feet = int(total // 12)
    inches = round(total - feet * 12, 1)
    if inches >= 12:                 # e.g. 11.96 rounds up to 12.0
        feet, inches = feet + 1, 0.0
    return feet, inches


def ft_in_to_cm(feet, inches=0):
    if feet < 0 or inches < 0:
        raise ValueError("Feet and inches can't be negative")
    return round((feet * 12 + inches) * CM_PER_INCH, 1)


def kg_to_st_lb(kg):
    """72 -> (11, 4.7): stone and pounds, pounds to 1 decimal."""
    total = kg / KG_PER_LB
    stone = int(total // 14)
    pounds = round(total - stone * 14, 1)
    if pounds >= 14:
        stone, pounds = stone + 1, 0.0
    return stone, pounds


def st_lb_to_kg(stone, pounds=0):
    if stone < 0 or pounds < 0:
        raise ValueError("Stone and pounds can't be negative")
    return round((stone * 14 + pounds) * KG_PER_LB, 1)


def kg_to_lb(kg):
    return kg / KG_PER_LB


def format_height(cm, unit="cm"):
    if unit == "ft":
        feet, inches = cm_to_ft_in(cm)
        return f"{feet} ft {round(inches):g} in" if round(inches) < 12 else f"{feet + 1} ft 0 in"
    return f"{cm:g} cm"


def format_weight(kg, unit="kg"):
    if unit == "st":
        stone, pounds = kg_to_st_lb(kg)
        return f"{stone} st {pounds:g} lb"
    return f"{kg:g} kg"


def format_change(kg, unit="kg"):
    """A weight change, e.g. -1.4 kg or -3.1 lb (stone are too big for weekly changes)."""
    if unit == "st":
        return f"{kg_to_lb(kg):+.1f} lb"
    return f"{kg:+.1f} kg"
