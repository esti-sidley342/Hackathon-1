"""Smoke test for the desktop app: opens every screen and checks nothing crashes.

Uses a temporary copy of the saved files, so your own profile and plans aren't touched.
Skipped if CustomTkinter isn't installed or there's no screen to draw on.
"""

import os
import shutil
import tempfile
import unittest

try:
    import customtkinter  # noqa: F401
    import tkinter
    tkinter.Tk().destroy()
    HAS_GUI = True
except Exception:          # not installed, or no display (e.g. a server)
    HAS_GUI = False


@unittest.skipUnless(HAS_GUI, "needs CustomTkinter and a display")
class DesktopAppTest(unittest.TestCase):
    def setUp(self):
        import matplotlib
        matplotlib.use("Agg")
        import meal_planner as mp
        from gui import data
        self.mp, self.data = mp, data
        self.dir = tempfile.mkdtemp()
        self.saved = {}
        for name in ("PROFILE_FILE", "WEIGHT_FILE", "HISTORY_FILE", "RATINGS_FILE", "CHARTS_DIR", "CUSTOM_FILE"):
            self.saved[name] = getattr(mp, name)
            setattr(mp, name, os.path.join(self.dir, os.path.basename(getattr(mp, name))))
        for name in ("WEEK_JSON", "TODAY_JSON"):
            self.saved[name] = getattr(data, name)
            setattr(data, name, os.path.join(self.dir, os.path.basename(getattr(data, name))))

    def tearDown(self):
        for name, value in self.saved.items():
            setattr(self.data if name in ("WEEK_JSON", "TODAY_JSON") else self.mp, name, value)
        shutil.rmtree(self.dir, ignore_errors=True)

    def test_every_screen_opens(self):
        from gui.app import MealPlannerApp
        from gui.screens import SCREENS
        errors = []
        app = MealPlannerApp()
        app.report_callback_exception = lambda *exc: errors.append(exc)
        app.withdraw()
        try:
            app.data._load()                    # load the recipes now rather than in the background
            for key in SCREENS:
                app.show(key)
                app.update()
            self.assertEqual(errors, [])
            # Working out a profile saves it and updates the sidebar
            profile = app.screens["profile"]
            app.show("profile")
            for key, value in (("height", "165"), ("weight", "72"), ("age", "32")):
                profile.inputs[key][0].delete(0, "end")
                profile.inputs[key][0].insert(0, value)
            profile.gender.set("Female")
            profile.calculate(save=True)
            self.assertEqual(self.mp.load_profile()["gender"], "female")
            self.assertIn("kcal", app.sidebar.limit.cget("text"))
            # Switching to feet and inches / stone and pounds keeps the same height and weight
            profile._unit_changed("height", {"cm": "cm", "ft": "ft in"}, "ft in")
            profile._unit_changed("weight", {"kg": "kg", "st": "st lb"}, "st lb")
            self.assertEqual([e.get() for e in profile.inputs["height"]], ["5", "5"])
            self.assertEqual([e.get() for e in profile.inputs["weight"]], ["11", "4.7"])
            profile.calculate(save=True)
            saved = self.mp.load_profile()
            self.assertAlmostEqual(saved["height_cm"], 165, delta=0.2)
            self.assertAlmostEqual(saved["weight_kg"], 72, delta=0.1)
            self.assertEqual(saved["units"], {"height": "ft", "weight": "st"})

            # Food preferences: leaving with unsaved changes asks first
            from gui import widgets
            prefs = app.screens["preferences"]
            app.show("preferences")
            app.update()
            self.assertFalse(prefs.has_unsaved_changes())
            prefs._toggle(prefs.groups[0], "love")
            self.assertTrue(prefs.has_unsaved_changes())
            answers = []
            original = widgets.ask_save
            try:
                widgets.ask_save = lambda *a: answers.append("asked") or "stay"
                app.show("home")
                self.assertEqual(app.current_key, "preferences")        # stayed
                widgets.ask_save = lambda *a: "save"
                app.show("home")
                self.assertEqual(app.current_key, "home")
                self.assertIn(prefs.groups[0], self.mp.load_preferences().favourite_groups)
                app.show("preferences")
                app.update()
                self.assertFalse(prefs.has_unsaved_changes())            # saved, so nothing to ask
                prefs._toggle(prefs.groups[1], "avoid")
                widgets.ask_save = lambda *a: "discard"
                app.show("home")
                self.assertNotIn(prefs.groups[1], self.mp.load_preferences().avoid_groups)
            finally:
                widgets.ask_save = original
            self.assertEqual(answers, ["asked"])
        finally:
            app.destroy()


if __name__ == "__main__":
    unittest.main()
