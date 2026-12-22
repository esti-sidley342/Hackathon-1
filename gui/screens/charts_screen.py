"""My charts: log your weight, see your weight trend and most eaten foods (seaborn charts)."""

import os
from datetime import date

import customtkinter as ctk
from PIL import Image

import meal_planner as mp
from gui import theme as t
from gui.base import Screen
from gui.widgets import Card, entry, field, label, primary_button
from tracking import WeightLog
from units import format_change, format_weight, st_lb_to_kg


class ChartsScreen(Screen):
    title = "My charts"

    def build(self):
        self.grid_rowconfigure(1, weight=1)
        self.header("My charts", f"Charts are also saved as pictures in your charts folder")
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=36, pady=(0, 24))
        body.grid_columnconfigure(1, weight=1)
        body.grid_rowconfigure(0, weight=1)

        left = Card(body, width=270)
        left.grid(row=0, column=0, sticky="ns", padx=(0, 16))
        left.grid_propagate(False)
        left.grid_columnconfigure(0, weight=1)
        label(left, "Log this week's weight", 16, "bold").grid(row=0, column=0, sticky="w", padx=20, pady=(18, 10))
        self.weight_title = field(left, "Weight")
        self.weight_title.grid(row=1, column=0, sticky="w", padx=20)
        self.weight_box = ctk.CTkFrame(left, fg_color="transparent")
        self.weight_box.grid(row=2, column=0, sticky="we", padx=20, pady=(4, 10))
        self.weight_entries = []
        field(left, "Date").grid(row=3, column=0, sticky="w", padx=20)
        self.day = entry(left)
        self.day.grid(row=4, column=0, sticky="we", padx=20, pady=(4, 0))
        self.error = label(left, "", 12, color=t.ORANGE_DARK, wrap=220)
        self.error.grid(row=5, column=0, sticky="w", padx=20)
        primary_button(left, "Save weight", self.save_weight).grid(row=6, column=0, sticky="we", padx=20, pady=(8, 16))
        field(left, "Recent").grid(row=7, column=0, sticky="w", padx=20)
        self.recent = ctk.CTkFrame(left, fg_color="transparent")
        self.recent.grid(row=8, column=0, sticky="we", padx=20, pady=(4, 0))
        self.recent.grid_columnconfigure(1, weight=1)
        self.change = label(left, "", 13, "bold", t.ACCENT_DARK, wrap=220)
        self.change.grid(row=9, column=0, sticky="w", padx=20, pady=(8, 12))
        self.recalc = label(left, "", 12, color=t.ORANGE_DARK, wrap=220)
        self.recalc.grid(row=10, column=0, sticky="w", padx=20)

        self.right = ctk.CTkScrollableFrame(body, fg_color="transparent")
        self.right.grid(row=0, column=1, sticky="nsew")
        self.right.grid_columnconfigure(0, weight=1)
        self.weight_card = self._chart_card(0, "Your weight", "")
        self.food_card = self._chart_card(1, "Your most eaten foods", "")

    def _chart_card(self, row, title, sub):
        card = Card(self.right)
        card.grid(row=row, column=0, sticky="we", pady=(0, 14), padx=(0, 6))
        card.grid_columnconfigure(0, weight=1)
        label(card, title, 16, "bold").grid(row=0, column=0, sticky="w", padx=18, pady=(14, 0))
        card.sub = label(card, sub, 12, color=t.MUTED)
        card.sub.grid(row=1, column=0, sticky="w", padx=18)
        card.picture = ctk.CTkLabel(card, text="", font=t.font(13), text_color=t.MUTED)
        card.picture.grid(row=2, column=0, sticky="we", padx=12, pady=(6, 14))
        return card

    def refresh(self):
        self.day.delete(0, "end")
        self.day.insert(0, date.today().isoformat())
        # One box for kg, two for stone and pounds (set on My profile & target)
        self.unit = "st" if self.data.profile.get("units", {}).get("weight") == "st" else "kg"
        for w in self.weight_box.winfo_children():
            w.destroy()
        parts = ("st", "lb") if self.unit == "st" else ("kg",)
        self.weight_entries = []
        for i, part in enumerate(parts):
            self.weight_box.grid_columnconfigure(i * 2, weight=1)
            e = entry(self.weight_box, width=60)
            e.grid(row=0, column=i * 2, sticky="we")
            e.bind("<Return>", lambda _: self.save_weight())
            label(self.weight_box, part, 12, color=t.MUTED).grid(row=0, column=i * 2 + 1, padx=(4, 8 if i == 0 else 0))
            self.weight_entries.append(e)
        self.error.configure(text="")
        self._draw_charts()

    def _draw_charts(self):
        log = self.data.weight_log()
        for w in self.recent.winfo_children():
            w.destroy()
        for r, e in enumerate(reversed(log.entries[-5:])):
            label(self.recent, date.fromisoformat(e["date"]).strftime("%d %b").lstrip("0"), 13, color=t.TEXT_2).grid(
                row=r, column=0, sticky="w", pady=2)
            label(self.recent, format_weight(e["weight_kg"], self.unit), 13, "bold").grid(row=r, column=1, sticky="e", pady=2)
        if len(log) > 1:
            weeks = (date.fromisoformat(log.entries[-1]["date"]) - date.fromisoformat(log.entries[0]["date"])).days // 7
            self.change.configure(text=f"{format_change(log.change(), self.unit)} in {weeks} week{'s' if weeks != 1 else ''}".replace("-", "−"))
        else:
            self.change.configure(text="")
        profile = self.data.profile
        latest = log.latest()
        if latest and profile.get("weight_kg") and abs(latest["weight_kg"] - profile["weight_kg"]) >= 2:
            self.recalc.configure(text=f"Your target was worked out at {format_weight(profile['weight_kg'], self.unit)} - recalculate it "
                                       "in My profile & target.")
        else:
            self.recalc.configure(text="")

        self.update_idletasks()
        width = max(int(self.right.winfo_width() / self._get_widget_scaling()) - 60, 560)
        import charts
        if len(log):
            path = charts.weight_chart(log.entries, profile, os.path.join(mp.CHARTS_DIR, "weight.png"),
                                       show=False, unit=self.unit)
            self._picture(self.weight_card, path, width)
            self.weight_card.sub.configure(text=f"{len(log)} weights logged, with the trend your target should give")
        else:
            self._empty(self.weight_card, "Log a weight on the left to start your chart.")
        history = self.data.history()
        if len(history):
            path = charts.popular_foods_chart(history, os.path.join(mp.CHARTS_DIR, "most_eaten_foods.png"), show=False)
            self._picture(self.food_card, path, width)
            self.food_card.sub.configure(text=f"From {len(history)} meals saved to your food history")
        else:
            self._empty(self.food_card, "Add a weekly plan to your food history to see what you eat most.")

    def _picture(self, card, path, width):
        image = Image.open(path)
        height = round(width * image.height / image.width)
        card.picture.configure(image=ctk.CTkImage(image, size=(width, height)), text="")
        card._image = image

    def _empty(self, card, text):
        card.picture.configure(image=None, text=text)
        card.sub.configure(text="")

    def save_weight(self):
        try:
            raws = [e.get().strip() for e in self.weight_entries]
            numbers = [float(r) if r else 0.0 for r in raws]
            if not raws[0]:
                raise ValueError
            weight = st_lb_to_kg(*numbers) if self.unit == "st" else numbers[0]
            day = date.fromisoformat(self.day.get().strip())
        except ValueError:
            unit = "stone and pounds" if self.unit == "st" else "kg"
            self.error.configure(text=f"Enter a weight in {unit} and a date like 2026-12-22.")
            return
        if day > date.today():
            self.error.configure(text="That date is in the future.")
            return
        log = self.data.weight_log()
        try:
            log.add(weight, day)
        except ValueError as error:
            self.error.configure(text=str(error))
            return
        log.save()
        self.app.toast.show(f"Saved {format_weight(weight, self.unit)}")
        self.refresh()
