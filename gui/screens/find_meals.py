"""Find meals: search the recipes with filters, add meals to today, or plan just today."""

import random

import customtkinter as ctk

from gui import theme as t
from gui.base import Screen
from gui.widgets import (Card, Dialog, entry, field, fmt, label, option_menu, primary_button, secondary_button,
                         segmented, small_button)
from kosher import KOSHER_DISCLAIMER, MEAT_SWAP, dairy_swaps
from meal_planner import DIETS, build_day_plan

MEALS = ["Breakfast", "Lunch", "Dinner", "Snack"]
PAGE = 20


def ingredients_text(meal, n=5):
    items = meal.get("ingredients", [])
    return ", ".join(items[:n]) + (" ..." if len(items) > n else "")


class FindMealsScreen(Screen):
    title = "Find meals"
    needs_meals = True

    def build(self):
        self.grid_rowconfigure(1, weight=1)
        self.header("Find meals", "Search 84,000 Food.com recipes - favourites are shown first.",
                    [("Plan just today", self.plan_today, True)])
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=36, pady=(0, 28))
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        f = Card(body, width=310)
        f.grid(row=0, column=0, sticky="ns", padx=(0, 16))
        f.grid_propagate(False)
        f.grid_columnconfigure(0, weight=1)
        label(f, "Filters", 17, "bold").grid(row=0, column=0, sticky="w", padx=20, pady=(18, 10))
        self.keyword = entry(f, placeholder_text="Search name or ingredient")
        self.keyword.grid(row=1, column=0, sticky="we", padx=20)
        self.keyword.bind("<Return>", lambda _: self.search())
        field(f, "Meal").grid(row=2, column=0, sticky="w", padx=20, pady=(14, 4))
        self.meal = segmented(f, MEALS, command=lambda _: self._meal_changed(), value="Dinner")
        self.meal.grid(row=3, column=0, sticky="we", padx=20)
        self.kcal_title = field(f, "")
        self.kcal_title.grid(row=4, column=0, sticky="w", padx=20, pady=(16, 0))
        self.kcal_note = label(f, "", 12, color=t.MUTED)
        self.kcal_note.grid(row=5, column=0, sticky="w", padx=20)
        self.kcal = ctk.CTkSlider(f, from_=100, to=1100, number_of_steps=100, button_color=t.ACCENT,
                                  button_hover_color=t.ACCENT_HOVER, progress_color=t.ACCENT, fg_color="#DCE5DF",
                                  command=lambda _: self._kcal_label())
        self.kcal.grid(row=6, column=0, sticky="we", padx=14, pady=(6, 0))
        field(f, "Diet").grid(row=7, column=0, sticky="w", padx=20, pady=(16, 4))
        self.diet = option_menu(f, [d.capitalize() for d in DIETS], width=270)
        self.diet.grid(row=8, column=0, sticky="we", padx=20)
        self.protein_title = field(f, "")
        self.protein_title.grid(row=9, column=0, sticky="w", padx=20, pady=(16, 0))
        self.protein = ctk.CTkSlider(f, from_=0, to=60, number_of_steps=12, button_color=t.ACCENT,
                                     button_hover_color=t.ACCENT_HOVER, progress_color=t.ACCENT, fg_color="#DCE5DF",
                                     command=lambda _: self._protein_label())
        self.protein.grid(row=10, column=0, sticky="we", padx=14, pady=(6, 0))
        primary_button(f, "Show meals", self.search).grid(row=11, column=0, sticky="we", padx=20, pady=(22, 20))

        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew")
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)
        top = ctk.CTkFrame(right, fg_color="transparent")
        top.grid(row=0, column=0, sticky="we", pady=(0, 10))
        top.grid_columnconfigure(0, weight=1)
        self.count = label(top, "", 15, "bold")
        self.count.grid(row=0, column=0, sticky="w")
        secondary_button(top, "Surprise me", self.surprise).grid(row=0, column=1)
        self.results = ctk.CTkScrollableFrame(right, fg_color="transparent")
        self.results.grid(row=1, column=0, sticky="nsew")
        self.results.grid_columnconfigure(0, weight=1)
        self.found = []
        self.wrap = 360

    def refresh(self):
        self.diet.set(self.data.diet.capitalize())
        self.protein.set(0)
        self._protein_label()
        self._meal_changed()

    def _meal_changed(self):
        meal = self.meal.get().lower()
        limit = self.data.meal_limits[meal]
        self.kcal.set(limit)
        self._kcal_label()
        self.search()

    def _kcal_label(self):
        meal = self.meal.get().lower()
        value = int(self.kcal.get())
        self.kcal_title.configure(text=f"Up to {value} kcal")
        limit = self.data.meal_limits[meal]
        self.kcal_note.configure(text=f"(your {meal} limit)" if value == limit else f"(your {meal} limit is {limit})")

    def _protein_label(self):
        value = int(self.protein.get())
        self.protein_title.configure(text=f"At least {value} g protein" if value else "Any amount of protein")

    # ---------- searching ----------
    def search(self):
        self.recommender = self.data.recommender(cooldowns=False)
        diet = self.diet.get().lower()
        found = self.data.search(max_calories=int(self.kcal.get()), meal_type=self.meal.get().lower(), diet=diet,
                                 min_protein=int(self.protein.get()), keyword=self.keyword.get(),
                                 preferences=self.recommender)
        favs = [m for m in found if self.recommender.favourite_matches(m)]
        others = [m for m in found if not self.recommender.favourite_matches(m)]
        # Weighted shuffle: meals the recommender rates higher tend to come first
        order = lambda m: random.random() ** (1 / max(self.recommender.weight(m), 0.01))
        favs.sort(key=order, reverse=True)
        others.sort(key=order, reverse=True)
        self.found = favs + others
        self.kosher = diet == "kosher"
        meal = self.meal.get().lower()
        plural = meal + ("es" if meal == "lunch" else "s")
        extra = f" · {fmt(len(favs))} with your favourites, shown first" if favs else ""
        self.count.configure(text=f"{fmt(len(self.found))} {plural} match{extra}")
        for w in self.results.winfo_children():
            w.destroy()
        self.update_idletasks()        # text width = list width minus the numbers and button on the right
        self.wrap = max(240, int(self.results.winfo_width() / self._get_widget_scaling()) - 310)
        self.shown = 0
        if not self.found:
            label(self.results, "No meals match. Try a higher calorie limit, less protein or another word.", 14,
                  color=t.TEXT_2).grid(row=0, column=0, sticky="w", pady=10)
            return
        self._more()
        self.results._parent_canvas.yview_moveto(0)

    def _more(self):
        if getattr(self, "more_button", None) is not None:
            self.more_button.destroy()
            self.more_button = None
        for m in self.found[self.shown:self.shown + PAGE]:
            self._card(m, self.shown)
            self.shown += 1
        if self.shown < len(self.found):
            self.more_button = secondary_button(self.results, f"Show {min(PAGE, len(self.found) - self.shown)} more",
                                                self._more)
            self.more_button.grid(row=self.shown, column=0, pady=10)

    def _why(self, meal):
        why = self.recommender.reason(meal)
        if not why:
            matches = self.recommender.favourite_matches(meal)
            why = matches[0] if matches else ""
        return why[:1].upper() + why[1:]

    def _card(self, meal, row, parent=None, highlight=False):
        card = Card(parent or self.results, border=t.ACCENT if highlight else t.BORDER)
        card.grid(row=row, column=0, sticky="we", pady=4, padx=(0, 6))
        card.grid_columnconfigure(0, weight=1)
        left = ctk.CTkFrame(card, fg_color="transparent")
        left.grid(row=0, column=0, sticky="we", padx=16, pady=12)
        left.grid_columnconfigure(0, weight=1)
        label(left, meal["name"].title() if meal["name"].islower() else meal["name"], 14, "bold", wrap=self.wrap).grid(
            row=0, column=0, sticky="w")
        why = self._why(meal)
        if why:
            label(left, "★ " + why, 12, "bold", t.ACCENT_DARK, wrap=self.wrap).grid(row=1, column=0, sticky="w")
        label(left, ingredients_text(meal, 4), 12, color=t.MUTED, wrap=self.wrap).grid(row=2, column=0, sticky="w")
        if self.kosher:
            kind = meal.get("kosher", "")
            note = f"Kosher: {kind}"
            if kind == MEAT_SWAP:
                note += " - swap " + "; ".join(f"{a} for {b}" for a, b in dairy_swaps(meal.get("ingredients", [])))
            label(left, note, 12, color=t.ORANGE_DARK, wrap=self.wrap).grid(row=3, column=0, sticky="w")
        for i, (value, unit) in enumerate(((meal["calories"], "kcal"), (f"{meal.get('protein', 0)} g", "protein"),
                                           (meal.get("minutes") or "–", "minutes")), start=1):
            box = ctk.CTkFrame(card, fg_color="transparent", width=70)
            box.grid(row=0, column=i, padx=6)
            label(box, str(value), 15, "bold", anchor="center").pack()
            label(box, unit, 11, color=t.MUTED, anchor="center").pack()
        small_button(card, "Add to today", lambda m=meal: self.add_today(m), width=104).grid(row=0, column=4, padx=(8, 16))

    def add_today(self, meal):
        today = self.data.today()
        today.add(meal)
        today.save()
        self.app.toast.show(f"Added to today - {fmt(today.total())} kcal so far")

    def surprise(self):
        if not self.found:
            return
        meal = random.choices(self.found, weights=[self.recommender.weight(m) for m in self.found])[0]
        dlg = Dialog(self, "Surprise!", 720, 250)
        dlg.grid_columnconfigure(0, weight=1)
        label(dlg, "How about this?", 17, "bold").grid(row=0, column=0, sticky="w", padx=20, pady=(18, 6))
        holder = ctk.CTkFrame(dlg, fg_color="transparent")
        holder.grid(row=1, column=0, sticky="we", padx=14)
        holder.grid_columnconfigure(0, weight=1)
        self._card(meal, 0, holder, highlight=True)
        buttons = ctk.CTkFrame(dlg, fg_color="transparent")
        buttons.grid(row=2, column=0, sticky="e", padx=20, pady=14)
        secondary_button(buttons, "Another one", lambda: (dlg.destroy(), self.surprise())).pack(side="left", padx=(0, 10))
        primary_button(buttons, "Close", dlg.destroy).pack(side="left")

    # ---------- plan just today ----------
    def plan_today(self):
        diet = self.diet.get().lower()
        target = self.data.daily_target
        meals, error = build_day_plan(target, diet, preferences=self.data.recommender())
        dlg = Dialog(self, "Plan just today", 620, 470)
        dlg.grid_columnconfigure(0, weight=1)
        label(dlg, "Today's plan", 18, "bold").grid(row=0, column=0, sticky="w", padx=24, pady=(20, 2))
        if error:
            label(dlg, error, 13, color=t.ORANGE_DARK, wrap=560).grid(row=1, column=0, sticky="w", padx=24)
            primary_button(dlg, "OK", dlg.destroy).grid(row=9, column=0, sticky="e", padx=24, pady=20)
            return
        total = sum(m["calories"] for m in meals)
        protein = sum(m.get("protein", 0) for m in meals)
        label(dlg, f"{fmt(total)} kcal of your {fmt(target)} kcal target · {protein} g protein", 13,
              color=t.MUTED).grid(row=1, column=0, sticky="w", padx=24, pady=(0, 10))
        for i, m in enumerate(meals, start=2):
            row = ctk.CTkFrame(dlg, fg_color=t.SUBTLE, corner_radius=10)
            row.grid(row=i, column=0, sticky="we", padx=24, pady=3)
            row.grid_columnconfigure(1, weight=1)
            label(row, m["type"].capitalize(), 12, "bold", t.MUTED, width=80).grid(row=0, column=0, padx=(12, 6), pady=8)
            label(row, m["name"], 13, "bold", wrap=330).grid(row=0, column=1, sticky="w")
            label(row, f"{m['calories']} kcal · {m.get('protein', 0)} g", 12, color=t.MUTED).grid(row=0, column=2, padx=12)
        if diet == "kosher":
            label(dlg, "Please note: " + KOSHER_DISCLAIMER, 11, color=t.ORANGE_DARK, wrap=560).grid(
                row=8, column=0, sticky="w", padx=24, pady=(8, 0))
        buttons = ctk.CTkFrame(dlg, fg_color="transparent")
        buttons.grid(row=9, column=0, sticky="e", padx=24, pady=18)

        def use():
            today = self.data.today()
            today.replace(meals)
            today.save()
            dlg.destroy()
            self.app.toast.show("Saved as today's meals")

        secondary_button(buttons, "Try again", lambda: (dlg.destroy(), self.plan_today())).pack(side="left", padx=(0, 10))
        primary_button(buttons, "Use this plan", use, width=130).pack(side="left")
