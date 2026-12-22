"""
Main-ingredient groups, shared by prepare_dataset.py and the app.

Each group has keywords (a word in an ingredient must START with one of them,
so 'mushroom' matches 'mushrooms') and exception phrases that are removed
first (so 'peanut butter' doesn't count as dairy, 'eggplant' isn't eggs).
"""

import re
from functools import lru_cache

INGREDIENT_GROUPS = {
    "Chicken": (["chicken"], []),
    "Beef": (["beef", "steak", "sirloin", "brisket", "ground chuck", "veal"], []),
    "Pork": (["pork", "bacon", "ham", "sausage", "prosciutto", "chorizo",
              "pepperoni", "salami", "pancetta"], []),
    "Lamb": (["lamb"], []),
    "Turkey": (["turkey"], []),
    "Fish & seafood": (["fish", "salmon", "tuna", "cod", "tilapia", "halibut", "trout",
                        "shrimp", "prawn", "crab", "lobster", "scallop", "clam", "mussel",
                        "anchov", "sardine", "seafood", "haddock", "mahi"], ["fish sauce"]),
    "Eggs": (["egg"], ["eggplant", "egg noodle", "egg replacer", "egg roll wrapper"]),
    "Dairy & cheese": (["milk", "cheese", "butter", "cream", "yogurt", "yoghurt", "parmesan",
                        "mozzarella", "cheddar", "ricotta", "feta", "ghee", "queso", "paneer",
                        "mascarpone", "gouda", "brie", "provolone", "gruyere", "romano", "colby",
                        "kefir", "creme fraiche", "half-and-half", "ranch", "alfredo", "pesto",
                        "tzatziki", "custard", "whey", "cheez", "velveeta", "labneh"],
                       ["peanut butter", "almond butter", "nut butter", "cashew butter",
                        "apple butter", "coconut milk", "coconut cream", "soy milk",
                        "almond milk", "rice milk", "oat milk", "cream of tartar",
                        "butternut", "butter bean", "non-dairy", "dairy-free", "vegan"]),
    "Tofu & soy": (["tofu", "tempeh", "edamame", "soybean"], []),
    "Beans & lentils": (["bean", "lentil", "chickpea", "garbanzo", "black-eyed pea",
                         "split pea", "kidney bean", "pinto"],
                        ["green bean", "jelly bean", "vanilla bean", "coffee bean",
                         "bean sprout", "string bean", "wax bean"]),
    "Pasta & noodles": (["pasta", "spaghetti", "macaroni", "noodle", "penne", "fettuccine",
                         "linguine", "lasagna", "orzo", "rigatoni", "fusilli", "ziti"], []),
    "Rice": (["rice"], ["rice vinegar", "rice wine", "rice flour", "rice milk",
                        "rice paper", "rice noodle", "rice cereal", "rice krispies"]),
    "Potatoes": (["potato"], ["potato chip", "potato starch", "potato flake", "potato flour"]),
    "Mushrooms": (["mushroom", "portobello", "shiitake", "porcini", "cremini"], []),
    "Nuts": (["almond", "walnut", "pecan", "cashew", "peanut", "pistachio", "hazelnut",
              "pine nut", "macadamia"], ["almond milk", "almond extract"]),
    "Tomatoes": (["tomato"], []),
    "Avocado": (["avocado"], []),
    "Spicy (chili)": (["jalapeno", "chili", "chile", "chilli", "cayenne", "chipotle",
                       "hot sauce", "red pepper flake", "habanero", "sriracha", "serrano",
                       "tabasco"], []),
}


def _compile(words):
    return re.compile(r"\b(" + "|".join(map(re.escape, words)) + ")")


# Compiled once: {group: (keyword regex, exception regex or None)}
GROUP_PATTERNS = {
    group: (_compile(words), _compile(exceptions) if exceptions else None)
    for group, (words, exceptions) in INGREDIENT_GROUPS.items()
}


def find_main_ingredients(ingredients):
    """Return the ingredient groups found in a list of ingredient strings."""
    text = " | ".join(ingredients).lower()
    found = []
    for group, (keywords, exceptions) in GROUP_PATTERNS.items():
        checked = exceptions.sub(" ", text) if exceptions else text
        if keywords.search(checked):
            found.append(group)
    return found


@lru_cache(maxsize=None)
def word_regex(word):
    """Regex for a free-text food word: matches the whole word and its plurals,
    e.g. 'mushrooms' -> mushroom(s), 'tomatoes' -> tomato(es), 'berry' -> berry/berries.
    'pea' doesn't match 'peanuts', and 'egg' doesn't match 'eggplant'."""
    stem = word.strip().lower()
    if stem.endswith("oes"):
        stem = stem[:-2]                      # tomatoes -> tomato
    elif stem.endswith("ies") and len(stem) > 4:
        stem = stem[:-3]                      # berries -> berr
    elif stem.endswith("y") and len(stem) > 4:
        stem = stem[:-1]                      # cherry -> cherr
    elif stem.endswith("s") and not stem.endswith("ss") and len(stem) > 3:
        stem = stem[:-1]                      # olives -> olive
    return re.compile(r"\b" + re.escape(stem) + r"(s|es|y|ies)?\b")
