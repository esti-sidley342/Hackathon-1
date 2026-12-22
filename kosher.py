"""
Kosher classification of recipes, based on their ingredient lists.

Every recipe is put in one category:
  "meat"              - contains meat or poultry (and no dairy)
  "meat (swap dairy)" - meat recipe that also uses dairy; kept, with a parve
                        swap suggested for each dairy ingredient
                        (butter -> margarine, cream -> parve cream...)
  "dairy"             - contains milk, butter, cheese, cream... (and no meat)
  "parve"             - neither meat nor dairy (vegetables, grains, eggs, kosher fish)
  "not kosher"        - contains a forbidden food, or mixes meat with fish

Rules applied:
  1. No pork, shellfish, non-kosher fish or other forbidden animals
  2. Meat (including poultry) is never cooked with dairy - dairy ingredients
     in meat recipes are swapped for parve versions
  3. No meat together with fish (a widely kept custom)

This works from ingredient names only. It can't check that the meat was
kosher-slaughtered or that products are certified - that's still up to the cook.
"""

import re

from ingredients import GROUP_PATTERNS

MEAT, DAIRY, PARVE, NOT_KOSHER = "meat", "dairy", "parve", "not kosher"

KOSHER_DISCLAIMER = (
    "Kosher labels are a guide only. The app works them out from ingredient names and can "
    "make mistakes, so it's up to you to check the kosher status of every ingredient and "
    "product (certification, meat and poultry, cheese, wine, gelatin, whey...) before you cook."
)
MEAT_SWAP = "meat (swap dairy)"
KOSHER_CATEGORIES = (MEAT, MEAT_SWAP, DAIRY, PARVE)

# Parve swaps for dairy ingredients in meat recipes, most specific first
DAIRY_SWAPS = [
    (r"cream of \w+ soup", "parve (non-dairy) cream soup"),
    (r"cream cheese", "parve cream cheese"),
    (r"sour cream", "parve sour cream"),
    (r"ice cream", "parve ice cream"),
    (r"whipped cream|whipping cream|heavy cream|double cream|single cream|light cream|\bcream\b",
     "parve cream (non-dairy whipping cream)"),
    (r"half-and-half|creamer", "parve creamer"),
    (r"buttermilk", "soy milk with a little lemon juice"),
    (r"butter|ghee", "margarine"),
    (r"condensed milk|evaporated milk", "coconut condensed milk"),
    (r"milk", "soy, oat or almond milk"),
    (r"yogh?urt|kefir|labneh|tzatziki", "soy or coconut yogurt"),
    (r"parmesan|romano", "parve parmesan or nutritional yeast"),
    (r"ranch", "parve ranch dressing"),
    (r"alfredo", "parve alfredo sauce"),
    (r"pesto", "pesto made without cheese"),
    (r"cheese|cheddar|mozzarella|ricotta|feta|queso|paneer|mascarpone|gouda|brie|"
     r"provolone|gruyere|colby|velveeta|cheez", "parve (dairy-free) cheese"),
]
DAIRY_SWAPS = [(re.compile(pattern), swap) for pattern, swap in DAIRY_SWAPS]


def _whole_words(words):
    """Whole words, with optional plural: 'ham' matches 'ham'/'hams' but not 'hamburger'."""
    return re.compile(r"\b(" + "|".join(map(re.escape, words)) + r")(s|es)?\b")


FORBIDDEN = _whole_words([
    # pork
    "pork", "bacon", "ham", "prosciutto", "pancetta", "chorizo", "pepperoni", "salami",
    "lard", "sausage", "spareribs", "pork rind", "guanciale", "andouille", "kielbasa",
    "bratwurst", "hot italian sausage", "speck", "mortadella",
    # shellfish and other seafood without fins and scales
    "shrimp", "prawn", "crab", "lobster", "scallop", "clam", "mussel", "oyster", "squid",
    "calamari", "octopus", "crawfish", "crayfish", "langoustine", "shellfish", "seafood",
    "catfish", "eel", "shark", "swordfish", "monkfish", "sturgeon", "caviar",
    # other animals, and gelatin (usually not kosher unless labelled)
    "rabbit", "frog", "frog leg", "snail", "escargot", "gelatin", "gelatine",
    "crabmeat", "crab meat", "lobster meat", "shrimp paste", "oyster sauce", "clam juice",
    "clamato",                      # tomato juice made with clam broth
])
# Kosher versions of foods on the list above
FORBIDDEN_EXCEPTIONS = re.compile(
    r"\b(turkey|beef|chicken|veal|lamb|veggie|vegetarian|vegan|soy|meatless|kosher|"
    r"plant-based|tofu) (bacon|ham|sausage|pepperoni|salami|chorizo|gelatin|kielbasa|hot dog)"
    r"|imitation bacon|kosher gelatin|agar|(vegetarian|vegan|mushroom) oyster sauce")

MEAT_WORDS = _whole_words([
    "chicken", "beef", "steak", "veal", "lamb", "mutton", "turkey", "duck", "goose", "venison",
    "brisket", "sirloin", "chuck", "hamburger", "meatball", "meatloaf", "hot dog", "frankfurter",
    "pastrami", "corned beef", "liver", "giblet", "oxtail", "short rib", "ground meat",
    "meat", "poultry", "cornish hen", "drumstick", "chicken thigh", "schnitzel",
    "hen", "game hen", "baking hen", "capon", "fowl", "quail", "pheasant", "squab",
])
MEAT_EXCEPTIONS = re.compile(
    r"\b(vegetarian|vegan|veggie|meatless|soy|imitation|plant-based|tofu|mock|"
    r"vegetable|coconut meat|crab ?meat|nut ?meat|eggplant|mushroom)\b[^|]*")

FISH_WORDS = _whole_words([
    "fish", "salmon", "tuna", "cod", "tilapia", "halibut", "trout", "anchovy", "anchovies",
    "sardine", "haddock", "mahi mahi", "sole", "flounder", "snapper", "sea bass", "herring",
    "mackerel", "carp", "whitefish", "lox", "pollock", "grouper", "branzino",
])
FISH_EXCEPTIONS = re.compile(r"fish sauce substitute|vegan fish")

DAIRY_WORDS, DAIRY_EXCEPTIONS = GROUP_PATTERNS["Dairy & cheese"]
# Plant "milks", butters and creams that the dairy pattern doesn't already skip
EXTRA_DAIRY_EXCEPTIONS = re.compile(
    r"\b(non-dairy|dairy-free|parve|pareve|vegan|soy|almond|oat|rice|cashew|coconut|hemp)"
    r" ?(milk|cheese|cream|creamer|butter|yogurt|sour cream)")


def _text(ingredients):
    return " | ".join(ingredients).lower()


def _dairy_text(text):
    text = EXTRA_DAIRY_EXCEPTIONS.sub(" ", text)
    if DAIRY_EXCEPTIONS is not None:
        text = DAIRY_EXCEPTIONS.sub(" ", text)
    return text


def is_dairy(ingredient):
    return bool(DAIRY_WORDS.search(_dairy_text(ingredient.lower())))


def dairy_swaps(ingredients):
    """[(ingredient, parve swap)] for every dairy ingredient in the list."""
    swaps = []
    for ingredient in ingredients:
        if not is_dairy(ingredient):
            continue
        lower = ingredient.lower()
        swap = next((s for pattern, s in DAIRY_SWAPS if pattern.search(lower)),
                    f"a parve (non-dairy) version of {ingredient}")
        swaps.append((ingredient, swap))
    return swaps


def kosher_ingredients(meal):
    """The meal's ingredients with dairy swapped out if it's a meat recipe that needs it."""
    if meal.get("kosher") != MEAT_SWAP:
        return list(meal.get("ingredients", []))
    swaps = dict(dairy_swaps(meal.get("ingredients", [])))
    return [swaps.get(i, i) for i in meal.get("ingredients", [])]


def kosher_category(ingredients):
    """Return (category, reason). Category is meat, dairy, parve or not kosher."""
    text = _text(ingredients)

    forbidden_text = FORBIDDEN_EXCEPTIONS.sub(" ", text)
    found = FORBIDDEN.search(forbidden_text)
    if found:
        return NOT_KOSHER, f"contains {found.group(0)}"

    has_meat = bool(MEAT_WORDS.search(MEAT_EXCEPTIONS.sub(" ", text)))
    has_dairy = bool(DAIRY_WORDS.search(_dairy_text(text)))
    has_fish = bool(FISH_WORDS.search(FISH_EXCEPTIONS.sub(" ", text)))

    if has_meat and has_fish:
        return NOT_KOSHER, "mixes meat and fish"
    if has_meat and has_dairy:
        return MEAT_SWAP, "meat with dairy - swap the dairy for parve versions"
    if has_meat:
        return MEAT, ""
    if has_dairy:
        return DAIRY, ""
    return PARVE, ""


def is_kosher(category):
    return category in KOSHER_CATEGORIES
