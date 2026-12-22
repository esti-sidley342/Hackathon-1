#!/usr/bin/env python3
"""
Meal Planner - desktop app.

Run:  python desktop_app.py
Needs: pip install -r requirements.txt  (CustomTkinter, pandas, matplotlib...)

Uses the same data and saved files as the command-line app (meal_planner.py).
"""

import matplotlib

matplotlib.use("Agg")          # charts are drawn to pictures, then shown in the app

from gui.app import MealPlannerApp  # noqa: E402


def main():
    app = MealPlannerApp()
    app.mainloop()


if __name__ == "__main__":
    main()
