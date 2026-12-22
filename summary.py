"""
Personalised weekly summary - simulated "generative" text.

Writes a short, friendly note about the user's new week, built from templates
filled in with what the recommender knows about them: their goal, their
5-star and regular meals, new meals chosen because of their tastes or real
Food.com patterns, the ingredients the week leans on, and practical cooking
tips. Several phrasings are kept for each sentence and one is picked at random,
so the note reads differently each week.
"""

import random
from collections import Counter

from kosher import MEAT_SWAP
from weekly_plan import DAYS, MAIN_MEALS

OPENINGS = [
    "Here's your week{goal}.",
    "Your new week is ready{goal}.",
    "This week's plan is set{goal}.",
]
GOALS = {
    "lose": " - built to help you lose weight steadily",
    "maintain": " - balanced to keep your weight steady",
    "bulk": " - with enough energy to help you bulk up",
}
CALORIE_LINES = [
    "Every day lands within {gap} kcal of your {target} kcal target, with about {protein} g of protein a day.",
    "Each day comes in within {gap} kcal of {target} kcal and averages {protein} g of protein.",
]
FAVOURITE_LINES = [
    "Your 5-star picks are back: {names}.",
    "As promised, your weekly must-haves are in: {names}.",
]
REGULAR_LINES = [
    "Regulars you rated 4/5 make an appearance too: {names}.",
    "You'll also see some regulars you enjoy: {names}.",
]
NEW_LINES = [
    "Something new to try: {items}.",
    "New this week: {items}.",
    "A few new ideas picked for you: {items}.",
]
THEME_LINES = [
    "The week leans on {groups}.",
    "Main ingredients this week: mostly {groups}.",
]


def _join(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " and " + items[-1]


def generate_week_summary(plan, recommender=None, profile=None, rng=None):
    rng = rng or random.Random()
    meals = plan.unique_recipes()
    main = [m for m in meals if m["type"] in MAIN_MEALS]
    stars = (lambda m: recommender.stars(m)) if recommender else (lambda m: None)
    lines = []

    goal = GOALS.get((profile or {}).get("goal"), "")
    lines.append(rng.choice(OPENINGS).format(goal=goal))
    gap = max(plan.target - plan.day_total(i) for i in range(len(plan.days)))
    lines.append(rng.choice(CALORIE_LINES).format(gap=max(gap, 0), target=plan.target,
                                                  protein=plan.average("protein")))

    five = [m["name"] for m in main if stars(m) == 5]
    four = [m["name"] for m in main if stars(m) == 4]
    if five:
        lines.append(rng.choice(FAVOURITE_LINES).format(names=_join(five)))
    if four:
        lines.append(rng.choice(REGULAR_LINES).format(names=_join(four[:3])))

    # New meals with a personal reason
    if recommender:
        new = []
        for m in main:
            if stars(m) is None:
                why = recommender.reason(m)
                if why and not why.startswith("has your favourite") and not why.endswith("which you like"):
                    new.append(f"{m['name']} ({why})")
        if new:
            lines.append(rng.choice(NEW_LINES).format(items="; ".join(rng.sample(new, min(3, len(new))))))

    groups = Counter(g for m in plan.all_meals_eaten() if m["type"] in MAIN_MEALS
                     for g in m.get("main_ingredients", []) if g != "Dairy & cheese")
    if groups:
        lines.append(rng.choice(THEME_LINES).format(groups=_join([g.lower() for g, _ in groups.most_common(3)])))

    # Practical tips
    people = getattr(plan, "people", 1)
    leftovers = sum(1 for i in range(len(plan.days)) for t in MAIN_MEALS if plan.is_leftover(i, t))
    if leftovers:
        lines.append(f"With {leftovers} leftover meals, you'll only cook {len(main)} main recipes "
                     f"this week - make extra on the first day of each.")
    if people > 1:
        biggest = max(((plan.servings_to_cook(i, t), plan.days[i][t]["name"])
                       for i in range(len(plan.days)) for t in MAIN_MEALS), default=(0, ""))
        lines.append(f"Cooking for {people}: check how many servings each recipe makes and scale it up - "
                     f"the biggest cook is {biggest[1]} ({biggest[0]} servings).")
    long_cooks = [(DAYS[i], plan.days[i][t]["name"]) for i in range(len(plan.days)) for t in MAIN_MEALS
                  if plan.days[i][t].get("minutes", 0) >= 90 and not plan.is_leftover(i, t)]
    if long_cooks:
        day, name = long_cooks[0]
        lines.append(f"Heads up: {name} on {day} takes 90+ minutes, so start it early.")
    if plan.kosher:
        swaps = [m["name"] for m in main if m.get("kosher") == MEAT_SWAP]
        if swaps:
            lines.append(f"Kosher note: {_join(swaps[:2])} need{'s' if len(swaps) == 1 else ''} "
                         "parve swaps - they're already on your shopping list.")
    if recommender and recommender.ratings is not None and len(recommender.ratings) < 5:
        lines.append("Rate your meals at the end of the week and next week's plan will fit you even better.")

    return " ".join(lines)
