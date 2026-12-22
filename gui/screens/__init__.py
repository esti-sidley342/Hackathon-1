"""Every screen of the app, in sidebar order."""

from gui.screens.charts_screen import ChartsScreen
from gui.screens.find_meals import FindMealsScreen
from gui.screens.home import HomeScreen
from gui.screens.insights import InsightsScreen
from gui.screens.preferences import PreferencesScreen
from gui.screens.profile import ProfileScreen
from gui.screens.rate import RateScreen
from gui.screens.shopping import ShoppingScreen
from gui.screens.weekly_plan import WeeklyPlanScreen

SCREENS = {
    "home": HomeScreen,
    "profile": ProfileScreen,
    "preferences": PreferencesScreen,
    "find": FindMealsScreen,
    "week": WeeklyPlanScreen,
    "shopping": ShoppingScreen,
    "rate": RateScreen,
    "charts": ChartsScreen,
    "insights": InsightsScreen,
}
