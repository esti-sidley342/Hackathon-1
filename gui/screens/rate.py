"""Rate meals: score last week's meals 1-5; the recommender learns from it."""

import customtkinter as ctk

from gui import theme as t
from gui.base import Screen
from gui.widgets import Banner, Card, label
from ratings import RATING_SCALE
from recommender import Recommender

TIMES = {1: "once", 2: "twice"}
SHORT = {1: "Don't want it again", 2: "Wait a while before having it again", 3: "Make it a once a month meal",
         4: "This is good, make it a regular", 5: "I love it - at least once a week"}


class RateScreen(Screen):
    title = "Rate meals"

    def build(self):
        self.grid_rowconfigure(2, weight=1)
        self.header("Rate last week's meals", "Your ratings decide what comes back, when, and which new meals you'll see.",
                    [("Save ratings", self.save, True)])
        scale = ctk.CTkFrame(self, fg_color="transparent")
        scale.grid(row=1, column=0, sticky="we", padx=36, pady=(0, 14))
        for i, (stars, text) in enumerate(RATING_SCALE.items()):
            scale.grid_columnconfigure(i, weight=1, uniform="scale")
            box = Card(scale)
            box.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 5, 0 if i == 4 else 5))
            ctk.CTkLabel(box, text=str(stars), width=28, height=28, corner_radius=14, fg_color=t.STAR_COLOURS[i],
                         text_color="#FFFFFF", font=t.font(13, "bold")).grid(row=0, column=0, padx=(12, 8), pady=12)
            label(box, SHORT[stars], 12, color=t.TEXT_2, wrap=120).grid(
                row=0, column=1, sticky="w", padx=(0, 10))

        self.list = ctk.CTkScrollableFrame(self, fg_color=t.CARD, corner_radius=14, border_color=t.BORDER, border_width=1)
        self.list.grid(row=2, column=0, sticky="nsew", padx=36)
        self.list.grid_columnconfigure(0, weight=1)
        self.learned = Banner(self, wrap=1000)
        self.learned.grid(row=3, column=0, sticky="we", padx=36, pady=(14, 24))

    def refresh(self):
        self.ratings = self.data.ratings()
        self.items = self.data.meals_to_rate()
        self.choice = {item["meal"]["name"]: self.ratings.stars(item["meal"]["name"]) for item in self.items}
        self._draw_list()
        self._learned()

    def _draw_list(self):
        for w in self.list.winfo_children():
            w.destroy()
        if not self.items:
            label(self.list, "Nothing to rate yet. Accept a weekly plan and add it to your food history - once you've "
                  "eaten the meals, rate them here.", 14, color=t.TEXT_2, wrap=900).grid(
                row=0, column=0, sticky="w", padx=16, pady=20)
            return
        self.rows = {}
        for r, item in enumerate(self.items):
            self._row(r, item)

    def _row(self, r, item):
        meal = item["meal"]
        name = meal["name"]
        row = ctk.CTkFrame(self.list, fg_color="transparent")
        row.grid(row=r, column=0, sticky="we", padx=8)
        row.grid_columnconfigure(0, weight=1)
        label(row, name, 14, "bold", wrap=520).grid(row=0, column=0, sticky="w", padx=8, pady=(10, 0))
        times = TIMES.get(item["times"], f"{item['times']} times")
        label(row, f"{meal.get('type', '').capitalize()} · eaten {times}", 12, color=t.MUTED).grid(
            row=1, column=0, sticky="w", padx=8, pady=(0, 10))
        buttons = ctk.CTkFrame(row, fg_color="transparent")
        buttons.grid(row=0, column=1, rowspan=2, padx=8)
        self.rows[name] = buttons
        self._buttons(name)
        if r < len(self.items) - 1:
            ctk.CTkFrame(self.list, fg_color="#EEF1EE", height=1).grid(row=r, column=0, sticky="swe", padx=16)

    def _buttons(self, name):
        holder = self.rows[name]
        for w in holder.winfo_children():
            w.destroy()
        current = self.choice.get(name)
        for n in range(1, 6):
            on = n == current
            colour = t.STAR_COLOURS[n - 1]
            ctk.CTkButton(holder, text=str(n), width=40, height=36, corner_radius=10, font=t.font(14, "bold"),
                          fg_color=colour if on else t.CARD, hover_color=colour if on else t.SUBTLE,
                          border_color=colour if on else t.FIELD_BORDER, border_width=1,
                          text_color="#FFFFFF" if on else t.TEXT_2,
                          command=lambda s=n: self._pick(name, s)).pack(side="left", padx=3)
        ctk.CTkButton(holder, text="Skip", width=52, height=36, corner_radius=10, font=t.font(13),
                      fg_color="transparent", hover_color=t.SUBTLE, text_color=t.MUTED,
                      command=lambda: self._pick(name, None)).pack(side="left", padx=(6, 0))

    def _pick(self, name, stars):
        self.choice[name] = stars
        self._buttons(name)

    def save(self):
        saved = 0
        for item in self.items:
            stars = self.choice.get(item["meal"]["name"])
            if stars and stars != self.ratings.stars(item["meal"]["name"]):
                self.ratings.rate(item["meal"], stars)
                saved += 1
        self.ratings.save()
        self.app.refresh_sidebar()
        self.app.toast.show(f"Saved {saved} rating{'s' if saved != 1 else ''} - new suggestions will use them")
        self.refresh()

    def _learned(self):
        liked, disliked = Recommender(ratings=self.ratings).top_tastes()
        join = lambda items: ", ".join(items[:-1]) + " and " + items[-1] if len(items) > 1 else items[0]
        parts = []
        if liked:
            parts.append(f"you seem to like {join(liked[:3]).lower()}")
        if disliked:
            parts.append(f"you're less keen on {join(disliked[:3]).lower()}")
        if parts:
            self.learned.set("What we've learned so far:", ", and ".join(parts) +
                             ". Recipes with ingredients you like will come up more often.")
        else:
            self.learned.set("What we'll learn:", "after a few ratings, the planner spots the ingredients you like "
                             "and suggests more meals with them.")
