"""Food insights: what the Food.com analysis (analysis.ipynb) found, and how the planner uses it."""

import os
import webbrowser

import customtkinter as ctk
from PIL import Image

from gui import theme as t
from gui.base import Screen
from gui.data import INSIGHTS_DIR
from gui.widgets import Card, label, link_button

# (title, finding, picture, statistics, how the app uses it) - numbers from analysis.ipynb
CARDS = [
    ("Each meal has its own size", "A typical breakfast is 258 kcal, lunch 352, dinner 431 and a snack 177.",
     "calories_by_meal.png", "Kruskal-Wallis H = 13,523, p < 0.001, ε² = 0.16 (large)", "Sets your per-meal limits"),
    ("Vegetarian dinners have about half the protein",
     "Median 14 g vs 30 g for other dinners - the gap is biggest at dinner.",
     "veg_protein.png", "Mann-Whitney U, one-sided, p < 0.001, r = 0.66 (large)", "Shows protein on every meal"),
    ("More calories, more protein - but not always",
     "Calories explain only 46% of protein, so some meals give far more protein for the same calories.",
     "protein_vs_calories.png", "Spearman ρ = 0.68, Pearson r = 0.68, p < 0.001", "Protein density feature"),
    ("Dinner calories follow a lognormal shape",
     "Lognormal fits best of four distributions; the normal curve fits worst.",
     "distribution_fit_left.png", "Lowest AIC and KS statistic (0.024) of the four fits", "Medians, not means, for limits"),
]
STREAKS = [("2.1×", "turkey after turkey"), ("2.0×", "tofu after beans & lentils"), ("0.7×", "tofu after chicken")]
ANALYSIS = os.path.join(INSIGHTS_DIR, "analysis.html")


class InsightsScreen(Screen):
    title = "Food insights"

    def build(self):
        self.grid_rowconfigure(1, weight=1)
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=0, column=0, sticky="we", padx=36, pady=(28, 12))
        bar.grid_columnconfigure(0, weight=1)
        label(bar, "Food insights", 26, "bold").grid(row=0, column=0, sticky="w")
        label(bar, "What 84,012 Food.com recipes and 1.1 million reviews tell us - and how the planner uses it",
              13, color=t.MUTED).grid(row=1, column=0, sticky="w")
        link_button(bar, "Open the full analysis", self.open_analysis).grid(row=1, column=1, sticky="e")

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.grid(row=1, column=0, sticky="nsew", padx=36)
        grid.grid_columnconfigure((0, 1), weight=1, uniform="c")
        grid.grid_rowconfigure((0, 1), weight=1, uniform="r")
        self.pictures = []
        for i, (title, finding, picture, stats, use) in enumerate(CARDS):
            r, c = divmod(i, 2)
            card = Card(grid)
            card.grid(row=r, column=c, sticky="nsew", padx=(0 if c == 0 else 8, 0 if c == 1 else 8), pady=(0, 14))
            card.grid_columnconfigure(0, weight=1)
            card.grid_rowconfigure(2, weight=1)
            label(card, title, 15, "bold").grid(row=0, column=0, columnspan=2, sticky="w", padx=18, pady=(14, 0))
            label(card, finding, 13, color=t.TEXT_2, wrap=440).grid(row=1, column=0, columnspan=2, sticky="w", padx=18)
            holder = ctk.CTkLabel(card, text="")
            holder.grid(row=2, column=0, columnspan=2, sticky="nsew", padx=12, pady=6)
            self.pictures.append((holder, os.path.join(INSIGHTS_DIR, picture)))
            ctk.CTkFrame(card, fg_color=t.BORDER, height=1).grid(row=3, column=0, columnspan=2, sticky="we", padx=18)
            label(card, stats, 11, color=t.MUTED, wrap=250).grid(row=4, column=0, sticky="w", padx=18, pady=(6, 12))
            label(card, use, 12, "bold", t.ACCENT_DARK).grid(row=4, column=1, sticky="e", padx=18, pady=(6, 12))

        strip = ctk.CTkFrame(self, fg_color=t.ACCENT_SOFT, corner_radius=12)
        strip.grid(row=2, column=0, sticky="we", padx=36, pady=(0, 24))
        head = ctk.CTkFrame(strip, fg_color="transparent")
        head.pack(side="left", padx=16, pady=12)
        label(head, "Cooks go in streaks", 14, "bold").pack(anchor="w")
        label(head, 'From 235,534 "made next" pairs', 12, color=t.TEXT_2).pack(anchor="w")
        for value, text in STREAKS:
            box = ctk.CTkFrame(strip, fg_color=t.CARD, corner_radius=10)
            box.pack(side="left", padx=6, pady=10)
            label(box, value, 14, "bold").pack(side="left", padx=(12, 6), pady=10)
            label(box, text, 13, color=t.TEXT_2).pack(side="left", padx=(0, 14))
        label(strip, "Used to order your week, with a variety rule", 12, "bold", t.ACCENT_DARK, wrap=150).pack(
            side="right", padx=16)
        self.bind("<Configure>", self._fit_pictures)
        self._size = None

    def refresh(self):
        self.after(50, self._fit_pictures)

    def _fit_pictures(self, _=None):
        """Fit each chart inside its card, keeping its shape."""
        holder = self.pictures[0][0]
        scale = self._get_widget_scaling()       # CTkImage sizes are before display scaling
        box = (int(holder.winfo_width() / scale) - 4, int(holder.winfo_height() / scale) - 4)
        if box[0] < 50 or box[1] < 50 or box == self._size:
            return
        self._size = box
        for holder, path in self.pictures:
            if not os.path.exists(path):
                holder.configure(text="(chart missing - run analysis.ipynb)", text_color=t.MUTED)
                continue
            image = Image.open(path)
            scale = min(box[0] / image.width, box[1] / image.height)
            size = (max(1, int(image.width * scale)), max(1, int(image.height * scale)))
            holder.configure(image=ctk.CTkImage(image, size=size))

    def open_analysis(self):
        if os.path.exists(ANALYSIS):
            webbrowser.open("file:///" + os.path.abspath(ANALYSIS).replace("\\", "/"))
        else:
            self.app.toast.show("Open analysis.ipynb in Jupyter or PyCharm to see the full analysis")
