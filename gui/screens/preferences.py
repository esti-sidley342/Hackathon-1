"""Food preferences: usual diet, favourite and avoided main ingredients, and other foods."""

import customtkinter as ctk

from gui import theme as t
from gui.base import Screen
from gui.widgets import Banner, Card, Chip, entry, fmt, label, segmented, small_button
from ingredients import DIET_EXCLUDED_GROUPS, DIET_ONLY_GROUPS
from kosher import KOSHER_DISCLAIMER
from meal_planner import ingredient_group_counts
from preferences import FoodPreferences

# Main ingredients that aren't offered for a diet: ones it can't include (no pork for kosher,
# no meat or fish for vegetarian...), and ones only for other diets (meat substitutes)
DIET_HIDDEN = {label: ({"Pork"} if key == "kosher" else set(DIET_EXCLUDED_GROUPS.get(key, set())))
               | {g for g, diets in DIET_ONLY_GROUPS.items() if key not in diets}
               for label, key in [("Any", "any"), ("Vegetarian", "vegetarian"), ("Vegan", "vegan"),
                                  ("Gluten-free", "gluten-free"), ("Kosher", "kosher")]}
CHOICES = [("love", "Love", t.ACCENT, 54), ("like", "Like", "#5E9E7C", 48), ("avoid", "Avoid", t.ORANGE, 58)]
ROW_COLOURS = {"love": (t.ACCENT_SOFT, t.ACCENT_BORDER, t.ACCENT_DARK),
               "like": ("#F1F7F3", "#CFE5D8", t.ACCENT_DARK),
               "avoid": (t.ORANGE_SOFT, t.ORANGE_BORDER, t.ORANGE_DARK)}
DIETS = [("Any", "any"), ("Vegetarian", "vegetarian"), ("Vegan", "vegan"),
         ("Gluten-free", "gluten-free"), ("Kosher", "kosher")]


class PreferencesScreen(Screen):
    title = "Food preferences"
    needs_meals = True

    def build(self):
        self.grid_rowconfigure(1, weight=1)
        self.header("Food preferences", "Foods you love come up most, foods you like a bit more often. "
                    "Foods to avoid are never suggested.",
                    [("Save preferences", self.save, True)])
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=36)
        body.grid_columnconfigure(0, weight=3, uniform="cols")
        body.grid_columnconfigure(1, weight=2, uniform="cols")
        body.grid_rowconfigure(1, weight=1)

        diet = Card(body)
        diet.grid(row=0, column=0, columnspan=2, sticky="we", pady=(0, 14))
        diet.grid_columnconfigure(1, weight=1)
        label(diet, "Usual diet", 15, "bold").grid(row=0, column=0, sticky="w", padx=20, pady=14)
        self.diet = segmented(diet, [d for d, _ in DIETS], command=self._diet_changed)
        self.diet.grid(row=0, column=1, sticky="w", padx=(16, 20))
        self.kosher_note = label(diet, "Please note: " + KOSHER_DISCLAIMER, 12, color=t.ORANGE_DARK, wrap=900)

        groups = Card(body)
        groups.grid(row=1, column=0, sticky="nsew", padx=(0, 8))
        groups.grid_columnconfigure(0, weight=1)
        groups.grid_rowconfigure(1, weight=1)
        head = ctk.CTkFrame(groups, fg_color="transparent")
        head.grid(row=0, column=0, sticky="w", padx=20, pady=(16, 8))
        label(head, "Main ingredients", 15, "bold").pack(side="left")
        label(head, "  · most common first", 13, color=t.MUTED).pack(side="left")
        self.group_frame = ctk.CTkScrollableFrame(groups, fg_color="transparent")
        self.group_frame.grid(row=1, column=0, sticky="nsew", padx=10, pady=(0, 12))
        self.group_frame.grid_columnconfigure((0, 1), weight=1, uniform="g")

        words = Card(body)
        words.grid(row=1, column=1, sticky="nsew", padx=(8, 0))
        words.grid_columnconfigure(0, weight=1)
        self.word_boxes = {}
        for row, (key, title, hint, fg, ink) in enumerate((
                ("fav", "Other foods you love", "e.g. salmon, lemon", t.ACCENT_SOFT, t.ACCENT_DARK),
                ("avoid", "Other foods to avoid", "e.g. cilantro, olives", t.ORANGE_SOFT, t.ORANGE_DARK))):
            label(words, title, 15, "bold").grid(row=row * 3, column=0, sticky="w", padx=20, pady=(18, 6))
            e = entry(words, placeholder_text=hint + " - press Enter to add", width=260)
            e.grid(row=row * 3 + 1, column=0, sticky="we", padx=20)
            e.bind("<Return>", lambda _, k=key: self._add_word(k))
            chips = ctk.CTkFrame(words, fg_color="transparent")
            chips.grid(row=row * 3 + 2, column=0, sticky="we", padx=20, pady=(8, 0))
            self.word_boxes[key] = (e, chips, fg, ink)

        self.result = Banner(self, wrap=1000)
        self.result.grid(row=2, column=0, sticky="we", padx=36, pady=(14, 24))

    # ---------- state ----------
    def refresh(self):
        prefs = self.data.preferences()
        self.group_state = {g: "love" for g in prefs.favourite_groups}
        self.group_state.update({g: "like" for g in prefs.like_groups})
        self.group_state.update({g: "avoid" for g in prefs.avoid_groups})
        self.words = {"fav": list(prefs.favourite_words), "avoid": list(prefs.avoid_words)}
        self.diet.set(next(d for d, k in DIETS if k == self.data.diet))
        self._diet_changed(self.diet.get())
        self.groups, self.counts = ingredient_group_counts()
        self._draw_groups()
        self._draw_words()
        self._show_count(prefs)
        self._saved = self._snapshot()

    def _diet_changed(self, value):
        if value == "Kosher":
            self.kosher_note.grid(row=1, column=0, columnspan=2, sticky="w", padx=20, pady=(0, 12))
        else:
            self.kosher_note.grid_remove()
        if hasattr(self, "groups"):
            self._draw_groups()             # e.g. no meat or fish for a vegetarian diet

    def _hidden(self):
        return DIET_HIDDEN.get(self.diet.get(), set())

    def _shown_groups(self):
        return [g for g in self.groups if g not in self._hidden()]

    def _draw_groups(self):
        for w in self.group_frame.winfo_children():
            w.destroy()
        groups = self._shown_groups()
        half = (len(groups) + 1) // 2
        for i, group in enumerate(groups):
            col, row = divmod(i, half)
            self._group_row(group, row, col)

    def _group_row(self, group, row, col):
        state = self.group_state.get(group, "")
        bg, border, ink = ROW_COLOURS.get(state, (t.SUBTLE, t.SUBTLE, t.TEXT))
        box = ctk.CTkFrame(self.group_frame, fg_color=bg, border_color=border, border_width=1, corner_radius=10)
        box.grid(row=row, column=col, sticky="we", padx=6, pady=3)
        box.grid_columnconfigure(0, weight=1)
        label(box, group, 13, "bold", ink).grid(row=0, column=0, sticky="w", padx=(12, 4), pady=(6, 0))
        label(box, f"{fmt(self.counts[group])} recipes", 11, color=t.MUTED).grid(row=1, column=0, sticky="w", padx=12, pady=(0, 6))
        for c, (key, text, on_bg, width) in enumerate(CHOICES, start=1):
            on = state == key
            ctk.CTkButton(box, text=text, width=width, height=26, corner_radius=8,
                          font=t.font(12, "bold"), fg_color=on_bg if on else "transparent",
                          hover_color=on_bg if on else t.CARD, text_color="#FFFFFF" if on else t.TEXT_2,
                          command=lambda g=group, k=key: self._toggle(g, k)).grid(
                row=0, column=c, rowspan=2, padx=(0, 10 if c == len(CHOICES) else 2))

    def _toggle(self, group, key):
        self.group_state[group] = "" if self.group_state.get(group) == key else key
        self._draw_groups()

    def _add_word(self, key):
        e = self.word_boxes[key][0]
        for word in e.get().split(","):
            word = word.strip().lower()
            other = "avoid" if key == "fav" else "fav"
            if word and word not in self.words[key]:
                self.words[key].append(word)
                if word in self.words[other]:
                    self.words[other].remove(word)
        e.delete(0, "end")
        self._draw_words()

    def _remove_word(self, key, word):
        self.words[key].remove(word)
        self._draw_words()

    def _draw_words(self):
        for key, (_, chips, fg, ink) in self.word_boxes.items():
            for w in chips.winfo_children():
                w.destroy()
            for i, word in enumerate(self.words[key]):
                Chip(chips, word, lambda k=key, w=word: self._remove_word(k, w), fg, ink).grid(
                    row=i // 3, column=i % 3, sticky="w", padx=(0, 6), pady=3)
            if not self.words[key]:
                label(chips, "None yet", 12, color=t.MUTED).grid(row=0, column=0, sticky="w")

    # ---------- saving ----------
    def _preferences(self):
        hidden = self._hidden()
        # Foods the diet rules out can't be loved or liked (but an "avoid" is kept)
        chosen = lambda level: [g for g, s in self.group_state.items()
                                if s == level and (level == "avoid" or g not in hidden)]
        return FoodPreferences(chosen("love"), chosen("avoid"), self.words["fav"], self.words["avoid"],
                               like_groups=chosen("like"))

    def _snapshot(self):
        """What's on screen, in a form that can be compared with what was saved."""
        prefs = self._preferences()
        typed = tuple(box[0].get().strip() for box in self.word_boxes.values())
        return (self.diet.get(), frozenset(prefs.favourite_groups), frozenset(prefs.like_groups),
                frozenset(prefs.avoid_groups), frozenset(prefs.favourite_words), frozenset(prefs.avoid_words), typed)

    def has_unsaved_changes(self):
        return self._built and hasattr(self, "_saved") and self._snapshot() != self._saved

    def save_changes(self):
        self.save()

    def _show_count(self, prefs):
        available = len(prefs.filter_meals(self.data.meals))
        self.result.set(f"{fmt(available)} meals",
                        "don't contain anything you're avoiding. This works from ingredient lists, "
                        "so don't rely on it for serious allergies.")

    def save(self):
        for key in self.word_boxes:          # words typed but not added with Enter
            if self.word_boxes[key][0].get().strip():
                self._add_word(key)
        prefs = self._preferences()
        self.data.update_profile(preferences=prefs.to_dict(), diet=dict(DIETS)[self.diet.get()])
        self._show_count(prefs)
        self._saved = self._snapshot()
        self.app.toast.show("Preferences saved")
