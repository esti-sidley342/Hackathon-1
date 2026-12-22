"""
Shopping list for a weekly meal plan.

Collects the ingredients of every recipe in the plan, merges different
spellings of the same thing ("garlic cloves", "garlic clove", "garlic"),
and groups them by supermarket section.

Food.com recipes list ingredient names without quantities, so the list
shows how many recipes and meals each ingredient is for.
"""

import re
import textwrap
from collections import defaultdict

from ingredients import find_main_ingredients
from kosher import KOSHER_DISCLAIMER, kosher_ingredients

# Things most kitchens already have - listed separately as "check you have"
BASICS = {"salt", "black pepper", "white pepper", "vegetable oil", "olive oil", "cooking spray",
          "sugar", "flour", "baking powder", "baking soda", "vanilla extract"}

# Different names for the same shopping item
SYNONYMS = {
    "pepper": "black pepper", "ground black pepper": "black pepper",
    "ground pepper": "black pepper", "cracked black pepper": "black pepper",
    "freshly ground black pepper": "black pepper", "ground white pepper": "white pepper",
    "kosher salt": "salt", "sea salt": "salt", "table salt": "salt", "coarse salt": "salt",
    "garlic clove": "garlic", "garlic cloves": "garlic", "clove garlic": "garlic",
    "oil": "vegetable oil", "cooking oil": "vegetable oil", "canola oil": "vegetable oil",
    "extra virgin olive oil": "olive oil", "light olive oil": "olive oil",
    "all-purpose flour": "flour", "plain flour": "flour", "granulated sugar": "sugar",
    "white sugar": "sugar", "vanilla": "vanilla extract", "egg": "eggs", "large eggs": "eggs",
    "egg whites": "eggs", "egg yolks": "eggs", "egg white": "eggs", "egg yolk": "eggs",
    "green onion": "green onions", "scallion": "green onions", "scallions": "green onions",
    "spring onions": "green onions", "spring onion": "green onions",
    "lemon, juice of": "lemons", "lemon": "lemons", "lime, juice of": "limes", "lime": "limes",
    "gingerroot": "ginger", "unsalted butter": "butter", "salted butter": "butter",
    "boneless skinless chicken breast": "chicken breasts",
    "boneless skinless chicken breasts": "chicken breasts",
    "boneless skinless chicken breast halves": "chicken breasts",
    "chicken breast": "chicken breasts", "chicken breast halves": "chicken breasts",
    "skinless chicken breasts": "chicken breasts", "powdered sugar": "icing sugar",
    "confectioners' sugar": "icing sugar", "bay leaf": "bay leaves", "cilantro": "coriander (cilantro)",
    "fresh coriander": "coriander (cilantro)", "celery ribs": "celery", "celery rib": "celery",
}
# "salt and pepper" style entries become two items
COMBINED = {"salt and pepper": ["salt", "black pepper"], "salt & pepper": ["salt", "black pepper"],
            "salt & freshly ground black pepper": ["salt", "black pepper"],
            "salt and black pepper": ["salt", "black pepper"]}
SKIP = {"water", "ice", "ice cubes", "boiling water", "cold water", "warm water", "hot water"}


def _words(*words):
    return re.compile(r"\b(" + "|".join(map(re.escape, words)) + ")")


# Checked in this order: the first section that matches wins
SECTIONS = [
    ("Dairy-free (parve) swaps", _words(
        "parve", "pareve", "non-dairy", "dairy-free", "margarine", "nutritional yeast",
        "soy, oat or almond milk", "soy or coconut yogurt", "soy milk", "coconut condensed milk",
        "almond milk", "oat milk", "rice milk", "soy yogurt", "coconut yogurt")),
    ("Pantry, sauces & tins", _words(
        "broth", "stock", "bouillon", "soup", "sauce", "paste", "ketchup", "mustard", "mayonnaise",
        "vinegar", "oil", "wine", "sherry", "beer", "syrup", "honey", "jam", "salsa", "canned",
        "diced tomatoes", "crushed tomatoes", "cornstarch", "coconut milk", "peanut butter",
        "olives", "capers", "raisins", "brown sugar", "chocolate", "cocoa", "extract", "yeast",
        "pickle", "relish", "dressing", "tahini", "breadcrumbs", "cracker", "chips",
        "whiskey", "rum", "brandy", "vodka",
        "icing sugar", "powdered sugar", "confectioners", "food coloring", "gelatin", "marshmallow")),
    ("Meat & fish", None),          # uses the ingredient groups from ingredients.py
    ("Herbs & spices", _words(
        "powder", "dried", "ground", "seasoning", "spice", "cumin", "paprika", "cinnamon",
        "nutmeg", "oregano", "thyme", "basil", "rosemary", "sage", "bay leaves", "parsley",
        "coriander", "dill", "mint", "chives", "turmeric", "cayenne", "flakes", "curry",
        "allspice", "cloves", "cardamom", "saffron", "garam masala", "tarragon", "marjoram",
        "garlic salt", "seasoning salt", "season salt", "celery salt", "onion salt", "sesame seeds",
        "essence", "five-spice", "za'atar", "sumac")),
    ("Dairy & eggs", None),
    ("Bread, grains & pasta", _words(
        "rice", "pasta", "spaghetti", "macaroni", "noodle", "penne", "fettuccine", "linguine",
        "lasagna", "bread", "tortilla", "pita", "bun", "roll", "bagel", "oats", "oatmeal",
        "quinoa", "couscous", "cornmeal", "flour", "barley", "bulgur", "cereal", "granola",
        "baking mix", "bisquick", "biscuit", "pastry", "pie crust", "pizza dough")),
    ("Fruit & vegetables", _words(
        "onion", "garlic", "tomato", "potato", "carrot", "celery", "pepper", "lettuce", "spinach",
        "cabbage", "kale", "broccoli", "cauliflower", "zucchini", "courgette", "cucumber",
        "mushroom", "avocado", "lemon", "lime", "orange", "apple", "banana", "berr", "grape",
        "mango", "pineapple", "peach", "pear", "ginger", "shallot", "scallion", "corn", "peas",
        "squash", "eggplant", "aubergine", "asparagus", "green bean", "sprout", "leek", "radish",
        "beet", "jalapeno", "chile", "chili", "cherry", "melon", "kiwi", "plum", "apricot",
        "arugula", "rocket", "chard", "fennel", "okra", "artichoke", "yam", "herb",
        "watermelon", "rhubarb", "strawberr", "blueberr", "raspberr", "cantaloupe", "nectarine")),
    ("Beans, nuts & seeds", _words(
        "bean", "lentil", "chickpea", "garbanzo", "almond", "walnut", "pecan", "cashew",
        "peanut", "pistachio", "hazelnut", "pine nut", "seeds", "tofu", "tempeh")),
]
MEAT_GROUPS = {"Chicken", "Beef", "Pork", "Lamb", "Turkey", "Fish & seafood"}
DAIRY_GROUPS = {"Dairy & cheese", "Eggs"}


def normalise(ingredient):
    """Turn one ingredient string into one or more shopping-list names."""
    name = re.sub(r"\s+", " ", ingredient.strip().lower())
    if name in COMBINED:
        return COMBINED[name]
    name = re.sub(r"^(fresh|freshly|fresh ground|freshly ground|chopped|minced|sliced|"
                  r"diced fresh|large|medium|small|cooked) ", "", name)
    name = SYNONYMS.get(name, name)
    # "ground cumin" and "cumin" are the same jar - but keep "ground beef"
    if name.startswith("ground ") and section_for(name[7:]) == "Herbs & spices":
        name = name[7:]
    if not name or name in SKIP:
        return []
    return [name]


def _plural_key(name):
    """Key used to merge singular/plural forms: 'onion'/'onions', 'tomato'/'tomatoes'."""
    if name.endswith("oes"):
        return name[:-2]
    if name.endswith("ies"):
        return name[:-3] + "y"
    if name.endswith("s") and not name.endswith("ss"):
        return name[:-1]
    return name


def section_for(name):
    if name in BASICS:
        return "Basics - check you have"
    for section, pattern in SECTIONS:
        if section == "Meat & fish":
            if MEAT_GROUPS & set(find_main_ingredients([name])):
                return section
        elif section == "Dairy & eggs":
            if DAIRY_GROUPS & set(find_main_ingredients([name])):
                return section
        elif pattern.search(name):
            return section
    return "Other"


SECTION_ORDER = ["Fruit & vegetables", "Meat & fish", "Dairy & eggs", "Dairy-free (parve) swaps",
                 "Bread, grains & pasta",
                 "Beans, nuts & seeds", "Pantry, sauces & tins", "Herbs & spices", "Other",
                 "Basics - check you have"]


class ShoppingList:
    """Ingredients needed for a weekly plan, grouped by supermarket section."""

    def __init__(self, plan):
        self.plan = plan
        self.people = getattr(plan, "people", 1)
        self._items = self._collect()

    def _collect(self):
        # For each ingredient: which recipes use it, and how many meals that covers
        recipes_for = defaultdict(set)
        meals_for = defaultdict(int)
        names_for = defaultdict(lambda: defaultdict(int))     # key -> spelling -> count
        times_eaten = defaultdict(int)
        for m in self.plan.all_meals_eaten():
            times_eaten[id(m)] += 1
        kosher = getattr(self.plan, "kosher", False)
        for recipe in self.plan.unique_recipes():
            # In a kosher plan, meat recipes use parve swaps (e.g. margarine, not butter)
            ingredients = kosher_ingredients(recipe) if kosher else recipe.get("ingredients", [])
            for ingredient in ingredients:
                for name in normalise(ingredient):
                    key = _plural_key(name)
                    names_for[key][name] += 1
                    if recipe["name"] not in recipes_for[key]:
                        recipes_for[key].add(recipe["name"])
                        meals_for[key] += times_eaten[id(recipe)]
        items = []
        for key, spellings in names_for.items():
            name = max(spellings, key=lambda s: (spellings[s], s.endswith("s")))
            items.append({"name": name, "section": section_for(name),
                          "recipes": sorted(recipes_for[key]), "meals": meals_for[key],
                          "servings": meals_for[key] * self.people})
        return items

    @property
    def items(self):
        return list(self._items)

    def by_section(self):
        sections = defaultdict(list)
        for item in self._items:
            sections[item["section"]].append(item)
        ordered = {}
        for section in SECTION_ORDER:
            if section in sections:
                ordered[section] = sorted(sections[section], key=lambda i: (-i["meals"], i["name"]))
        return ordered

    def to_text(self):
        lines = ["=" * 60, "SHOPPING LIST FOR THE WEEK", "=" * 60,
                 "Quantities aren't included in the recipe data - check each recipe.",
                 "(R = number of recipes that use it, S = servings to cook with it"
                 + (f" for {self.people} people)" if self.people > 1 else ")")]
        for section, items in self.by_section().items():
            lines.append(f"\n{section.upper()}")
            for item in items:
                lines.append(f"  [ ] {item['name']:<38} R{len(item['recipes'])} S{item['servings']}")
        lines.append(f"\nTotal: {len(self._items)} items")
        if getattr(self.plan, "kosher", False):
            lines.append("\n" + textwrap.fill("PLEASE NOTE: " + KOSHER_DISCLAIMER + " Look for a reliable "
                                              "kosher certification on packaged products.", width=60))
        return "\n".join(lines)
