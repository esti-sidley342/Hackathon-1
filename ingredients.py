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
    "Eggs": (["egg"], ["eggplant", "egg noodle", "egg replacer", "egg roll wrapper", "eggless"]),
    "Dairy & cheese": (["milk", "cheese", "butter", "cream", "yogurt", "yoghurt", "parmesan",
                        "mozzarella", "cheddar", "ricotta", "feta", "ghee", "queso", "paneer",
                        "mascarpone", "gouda", "brie", "provolone", "gruyere", "romano", "colby",
                        "kefir", "creme fraiche", "half-and-half", "ranch", "alfredo", "pesto",
                        "tzatziki", "custard", "whey", "cheez", "velveeta", "labneh"],
                       ["peanut butter", "almond butter", "nut butter", "cashew butter",
                        "apple butter", "coconut milk", "coconut cream", "soy milk",
                        "almond milk", "rice milk", "oat milk", "cream of tartar",
                        "butternut", "butter bean", "non-dairy", "dairy-free", "vegan", "creamy",
                        "romano bean", "o'brien"]),
    "Tofu & soy": (["tofu", "tempeh", "edamame", "soybean"], []),
    "Meat substitutes": ([], []),          # matched with MEAT_SUBSTITUTE below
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


# Main ingredients each diet can't include. Food.com's diet tags are sometimes wrong
# (a "vegan" salad with feta), so the app checks these as well as the tag.
MEAT_AND_FISH = {"Chicken", "Beef", "Pork", "Lamb", "Turkey", "Fish & seafood"}
DIET_EXCLUDED_GROUPS = {"vegetarian": MEAT_AND_FISH,
                        "vegan": MEAT_AND_FISH | {"Eggs", "Dairy & cheese"}}
# Groups only offered as preferences for some diets
DIET_ONLY_GROUPS = {"Meat substitutes": {"vegetarian", "vegan"}}


def _compile(words):
    return re.compile(r"\b(" + "|".join(map(re.escape, words)) + ")")


def _whole_ingredient(markers):
    """Regex removing every ingredient (between the ' | ' separators) that contains one of `markers`."""
    return r"[^|]*\b(?:" + markers + r")[^|]*"


# Plant-based versions don't count as the animal food: "vegetarian sausage" isn't pork,
# "vegan egg substitute" isn't eggs, "soy yogurt" or "oat milk" isn't dairy
MEAT_FREE = (r"vegan|vegetarian|veggie|soya?\b|meatless|meat-free|meat substitute|plant[- ]based|"
             r"imitation bacon|faux|mock|tofurky|quorn|boca\b|morningstar|gardein|yve|gimme lean|seitan")
FISH_FREE = r"vegan|vegetarian|veggie|plant[- ]based|faux|mock"          # imitation crab IS fish (surimi)
DAIRY_EGG_FREE = (r"vegan|soya?\b|soymilk|non-?dairy|dairy-free|plant[- ]based|plant milk|nut milk|oat milk|"
                  r"rice milk|hemp milk|cashew|almond milk|coconut|egg replacer|egg-free|eggless|flax egg|"
                  r"chia egg|tofutti|daiya")
PLANT_BASED = {**{g: MEAT_FREE for g in ("Chicken", "Beef", "Pork", "Lamb", "Turkey")},
               "Fish & seafood": FISH_FREE, "Eggs": DAIRY_EGG_FREE, "Dairy & cheese": DAIRY_EGG_FREE}

# Meat substitutes: named products, or a plant-based word before a meat word
# ("vegetarian ground beef", "soy chorizo", "veggie burgers") - but not broths, sauces or seasonings
MEAT_SUBSTITUTE = re.compile(
    r"\b(seitan|tvp\b|textured (vegetable|soy) protein|vital wheat gluten|quorn|tofurky|gardein|gimme lean|"
    r"boca\b|morningstar|yve|meat substitute|meat analog)"
    r"|\b(vegan|vegetarian|veggie|soya?|meatless|meat-free|plant[- ]based|imitation)[ -]+(?:[a-z'-]+ ){0,2}"
    r"(chicken|beef|sausage|bacon|ham\b|hamburger|burger|pepperoni|chorizo|crumble|meat\b|patt|ground|strip|"
    r"nugget|hot dog|frank|deli|turkey|steak|meatball)")
NOT_SUBSTITUTE = re.compile(_whole_ingredient(r"broth|stock|bouillon|seasoning|soup|sauce|gravy|flavou?r|"
                                              r"base\b|powder|mix\b|crab|lobster|seafood"))


def _exceptions(group, exceptions):
    # Whole plant-based ingredients go first, so "vegan cheese" is removed as a whole
    # rather than just the word "vegan"
    parts = [_whole_ingredient(PLANT_BASED[group])] if group in PLANT_BASED else []
    if exceptions:
        parts.append(r"\b(" + "|".join(map(re.escape, exceptions)) + ")")
    return re.compile("|".join(parts)) if parts else None


# Compiled once: {group: (keyword regex, exception regex or None)}
GROUP_PATTERNS = {
    group: (_compile(words) if words else MEAT_SUBSTITUTE,
            _exceptions(group, exceptions) if words else NOT_SUBSTITUTE)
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
