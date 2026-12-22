"""My profile & daily target: body details, exercise, goal -> daily calories and meal limits."""

import customtkinter as ctk

from calorie_calculator import (GOAL_PACES, calculate_goal_target, estimate_maintenance_with_routine,
                                goal_allowed, meal_limits)
from exercise import EXERCISE_TYPES, LIFESTYLES, PROTEIN_ACTIVE, Exercise, ExerciseRoutine
from gui import theme as t
from gui.base import Screen
from gui.widgets import (Card, Dialog, StatCard, entry, field, fmt, label, option_menu, primary_button,
                         secondary_button, segmented, small_button, small_segmented)
from meal_planner import MEAL_TYPES
from units import (HEIGHT_UNITS, WEIGHT_UNITS, cm_to_ft_in, format_height, format_weight, ft_in_to_cm,
                   kg_to_st_lb, st_lb_to_kg)

GOALS = [("Lose weight", "lose"), ("Maintain", "maintain"), ("Bulk up", "bulk")]
LIMITS = {"height": (120, 230, "Height", "cm"), "weight": (30, 300, "Weight", "kg"), "age": (18, 100, "Age", "years")}


def short_pace(label_text):
    """'Steady (about 0.5 kg a week)' -> 'Steady'; 'Lean bulk (...)' -> 'Lean'."""
    return label_text.split(" (")[0].split(" ")[0]


class ProfileScreen(Screen):
    title = "My profile & daily target"

    def build(self):
        self.grid_rowconfigure(1, weight=1)
        self.header("My profile & daily target",
                    "Your details set your daily calories. It's an estimate for healthy adults, not medical advice.")
        body = ctk.CTkFrame(self, fg_color="transparent")
        body.grid(row=1, column=0, sticky="nsew", padx=36, pady=(0, 28))
        body.grid_columnconfigure(0, weight=5, uniform="cols")
        body.grid_columnconfigure(1, weight=7, uniform="cols")
        body.grid_rowconfigure(0, weight=1)
        self._build_about(body)
        self._build_target(body)

    # ---------- left: about you ----------
    def _build_about(self, body):
        card = Card(body)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(8, weight=1)
        label(card, "About you", 17, "bold").grid(row=0, column=0, sticky="w", padx=22, pady=(20, 10))

        field(card, "Gender").grid(row=1, column=0, sticky="w", padx=22)
        self.gender = segmented(card, ["Male", "Female"], value="Female")
        self.gender.grid(row=2, column=0, sticky="we", padx=22, pady=(4, 12))

        # Height and weight, each with a switch between metric and imperial units
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.grid(row=3, column=0, sticky="we", padx=22)
        row.grid_columnconfigure((0, 1), weight=1, uniform="inputs")
        self.units = {"height": "cm", "weight": "kg"}
        self.unit_switch, self.unit_boxes, self.inputs = {}, {}, {}
        for i, (key, title, options) in enumerate((("height", "Height", HEIGHT_UNITS),
                                                   ("weight", "Weight", WEIGHT_UNITS))):
            box = ctk.CTkFrame(row, fg_color="transparent")
            box.grid(row=0, column=i, sticky="we", padx=(0, 8) if i == 0 else (8, 0))
            box.grid_columnconfigure(0, weight=1)
            field(box, title).grid(row=0, column=0, sticky="w")
            switch = small_segmented(box, list(options.values()),
                                     command=lambda text, k=key, o=options: self._unit_changed(k, o, text))
            switch.grid(row=0, column=1, sticky="e")
            holder = ctk.CTkFrame(box, fg_color="transparent")
            holder.grid(row=1, column=0, columnspan=2, sticky="we", pady=(4, 0))
            self.unit_switch[key], self.unit_boxes[key] = switch, holder
        age_row = ctk.CTkFrame(card, fg_color="transparent")
        age_row.grid(row=4, column=0, sticky="we", padx=22, pady=(10, 6))
        field(age_row, "Age").pack(side="left")
        self.inputs["age"] = [entry(age_row, width=70)]
        self.inputs["age"][0].pack(side="left", padx=(10, 0))
        self.inputs["age"][0].bind("<Return>", lambda _: self.calculate(save=True))
        self.bmi = label(age_row, "", 13, color=t.TEXT_2)
        self.bmi.pack(side="right")

        field(card, "Outside exercise, how active is your day?").grid(row=5, column=0, sticky="w", padx=22, pady=(6, 0))
        self.lifestyle = option_menu(card, [name for name, _ in LIFESTYLES], width=300,
                                     command=lambda _: self.calculate(save=True))
        self.lifestyle.grid(row=6, column=0, sticky="we", padx=22, pady=(4, 12))

        ex = ctk.CTkFrame(card, fg_color="transparent")
        ex.grid(row=7, column=0, sticky="we", padx=22)
        ex.grid_columnconfigure(0, weight=1)
        field(ex, "Your exercise").grid(row=0, column=0, sticky="w")
        self.exercise_list = ctk.CTkFrame(ex, fg_color="transparent")
        self.exercise_list.grid(row=1, column=0, sticky="we", pady=(4, 0))
        self.exercise_list.grid_columnconfigure(0, weight=1)
        ctk.CTkButton(ex, text="+ Add exercise", command=self._add_exercise, fg_color=t.CARD,
                      hover_color=t.ACCENT_SOFT, border_color=t.ACCENT_BORDER, border_width=1,
                      text_color=t.ACCENT_DARK, font=t.font(13, "bold"), corner_radius=10,
                      height=36).grid(row=2, column=0, sticky="we", pady=(6, 0))

        primary_button(card, "Recalculate", lambda: self.calculate(save=True)).grid(
            row=9, column=0, sticky="we", padx=22, pady=(12, 22))

    # ---------- right: numbers and target ----------
    def _build_target(self, body):
        right = ctk.CTkFrame(body, fg_color="transparent")
        right.grid(row=0, column=1, sticky="nsew", padx=(10, 0))
        right.grid_columnconfigure(0, weight=1)
        right.grid_rowconfigure(1, weight=1)

        stats = ctk.CTkFrame(right, fg_color="transparent")
        stats.grid(row=0, column=0, sticky="we", pady=(0, 16))
        for i in range(3):
            stats.grid_columnconfigure(i, weight=1, uniform="stats")
        self.bmr_card = StatCard(stats, "At rest (BMR)", unit="kcal")
        self.exercise_card = StatCard(stats, "Exercise, per day", unit="kcal")
        self.keep_card = StatCard(stats, "To keep your weight", unit="kcal")
        for i, c in enumerate((self.bmr_card, self.exercise_card, self.keep_card)):
            c.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 7, 0 if i == 2 else 7))

        card = Card(right)
        card.grid(row=1, column=0, sticky="nsew")
        card.grid_columnconfigure(0, weight=1)
        pad = 22

        top = ctk.CTkFrame(card, fg_color="transparent")
        top.grid(row=0, column=0, sticky="we", padx=pad, pady=(20, 0))
        top.grid_columnconfigure(0, weight=1)
        field(top, "Your goal").grid(row=0, column=0, sticky="w")
        self.pace_title = field(top, "How fast?")
        self.pace_title.grid(row=0, column=1, sticky="w")
        self.goal = segmented(top, [g for g, _ in GOALS], command=self._goal_changed, value="Lose weight")
        self.goal.grid(row=1, column=0, sticky="w", pady=(4, 0))
        self.pace_box = ctk.CTkFrame(top, fg_color="transparent", width=1, height=1)
        self.pace_box.grid(row=1, column=1, sticky="w", pady=(4, 0))
        self.pace = None

        mid = ctk.CTkFrame(card, fg_color="transparent")
        mid.grid(row=1, column=0, sticky="we", padx=pad, pady=(18, 0))
        mid.grid_columnconfigure(1, weight=1)
        left = ctk.CTkFrame(mid, fg_color="transparent")
        left.grid(row=0, column=0, sticky="nw")
        field(left, "Your daily target").pack(anchor="w")
        num = ctk.CTkFrame(left, fg_color="transparent")
        num.pack(anchor="w")
        self.target = label(num, "–", 44, "bold", t.ACCENT_DARK)
        self.target.pack(side="left")
        label(num, "kcal", 16, "bold", t.ACCENT_DARK).pack(side="left", padx=(6, 0), pady=(18, 0))
        self.change = label(left, "", 13, color=t.TEXT_2)
        self.change.pack(anchor="w")
        rng = ctk.CTkFrame(mid, fg_color="transparent")
        rng.grid(row=0, column=1, sticky="nwe", padx=(28, 0))
        self.range_title = label(rng, "", 13, "bold", t.TEXT_2)
        self.range_title.pack(anchor="w")
        self.range_bar = ctk.CTkCanvas(rng, height=48, bg=t.CARD, highlightthickness=0)
        self.range_bar.pack(fill="x", pady=(6, 0))
        self.range_bar.bind("<Configure>", lambda _: self._draw_range())
        self._range = None

        self.note = ctk.CTkFrame(card, fg_color=t.NOTE_BG, border_color=t.NOTE_BORDER, border_width=1,
                                 corner_radius=10)
        self.note_text = label(self.note, "", 13, color=t.ORANGE_DARK, wrap=470)
        self.note_text.pack(anchor="w", padx=14, pady=10)

        field(card, "Limit per meal").grid(row=3, column=0, sticky="w", padx=pad, pady=(16, 4))
        tiles = ctk.CTkFrame(card, fg_color="transparent")
        tiles.grid(row=4, column=0, sticky="we", padx=pad)
        self.limit_tiles = {}
        for i, meal in enumerate(MEAL_TYPES):
            tiles.grid_columnconfigure(i, weight=1, uniform="tiles")
            tile = ctk.CTkFrame(tiles, fg_color=t.SUBTLE, corner_radius=10)
            tile.grid(row=0, column=i, sticky="we", padx=(0 if i == 0 else 5, 0 if i == 3 else 5))
            label(tile, meal.capitalize() + ("s" if meal == "snack" else ""), 12, color=t.MUTED).pack(
                anchor="w", padx=12, pady=(8, 0))
            value = label(tile, "–", 18, "bold")
            value.pack(anchor="w", padx=12, pady=(0, 8))
            self.limit_tiles[meal] = value

        self.protein = ctk.CTkFrame(card, fg_color=t.ACCENT_SOFT, corner_radius=10)
        self.protein.grid(row=5, column=0, sticky="we", padx=pad, pady=(16, 22))
        self.protein.grid_columnconfigure(1, weight=1)
        self.protein_g = label(self.protein, "", 20, "bold", t.ACCENT_DARK)
        self.protein_g.grid(row=0, column=0, padx=(14, 12), pady=12)
        self.protein_text = label(self.protein, "", 13, color=t.TEXT_2, wrap=420)
        self.protein_text.grid(row=0, column=1, sticky="w", padx=(0, 14), pady=12)

    # ---------- filling in from the saved profile ----------
    def refresh(self):
        p = self.data.profile
        self.gender.set("Male" if p.get("gender") == "male" else "Female")
        saved_units = p.get("units", {})
        self.units = {"height": "ft" if saved_units.get("height") == "ft" else "cm",
                      "weight": "st" if saved_units.get("weight") == "st" else "kg"}
        self.unit_switch["height"].set(HEIGHT_UNITS[self.units["height"]])
        self.unit_switch["weight"].set(WEIGHT_UNITS[self.units["weight"]])
        self._make_inputs("height", p.get("height_cm"))
        self._make_inputs("weight", p.get("weight_kg"))
        self.inputs["age"][0].delete(0, "end")
        if p.get("age"):
            self.inputs["age"][0].insert(0, str(p["age"]))
        self.routine = ExerciseRoutine.from_dict(p.get("routine"))
        if "routine" not in p and p.get("activity") in dict(LIFESTYLES):
            self.routine.lifestyle = p["activity"]
        self.lifestyle.set(self.routine.lifestyle)
        goal = p.get("goal", "lose")
        self.goal.set(next(g for g, k in GOALS if k == goal))
        self._make_pace(goal, p.get("pace"))
        if all(p.get(k) for k in ("height_cm", "weight_kg", "age", "gender")):
            self.calculate(save=False)
        else:
            self._show_exercises(None)
            self._clear("Enter your details on the left, then press Recalculate.")

    def _make_pace(self, goal, saved_label=None):
        if self.pace is not None:
            self.pace.destroy()
            self.pace = None
        paces = GOAL_PACES[goal]
        if len(paces) == 1:
            self.pace_title.grid_remove()
            return
        self.pace_title.grid()
        names = [short_pace(name) for name, _ in paces]
        value = short_pace(saved_label) if saved_label and short_pace(saved_label) in names else names[len(names) // 2]
        self.pace = segmented(self.pace_box, names, command=lambda _: self.calculate(save=True), value=value)
        self.pace.pack()

    def _goal_changed(self, _):
        goal = dict(GOALS)[self.goal.get()]
        self._make_pace(goal)
        self.calculate(save=True)

    # ---------- exercise ----------
    def _weight(self):
        w, _ = self._read_metric("weight")
        return w

    # ---------- units ----------
    def _make_inputs(self, key, metric_value=None):
        """Show one box (cm / kg) or two (ft + in / st + lb), filled in from a value in cm or kg."""
        holder = self.unit_boxes[key]
        for w in holder.winfo_children():
            w.destroy()
        unit = self.units[key]
        if unit in ("ft", "st"):
            parts = (("ft", "in") if unit == "ft" else ("st", "lb"))
            values = (cm_to_ft_in if unit == "ft" else kg_to_st_lb)(metric_value) if metric_value else ("", "")
        else:
            parts = (unit,)
            values = (f"{metric_value:g}",) if metric_value else ("",)
        self.inputs[key] = []
        for i, (part, value) in enumerate(zip(parts, values)):
            holder.grid_columnconfigure(i * 2, weight=1)
            e = entry(holder, f"{value:g}" if isinstance(value, (int, float)) else value, width=60)
            e.grid(row=0, column=i * 2, sticky="we")
            e.bind("<Return>", lambda _: self.calculate(save=True))
            label(holder, part, 12, color=t.MUTED).grid(row=0, column=i * 2 + 1, padx=(4, 8 if i == 0 else 0))
            self.inputs[key].append(e)

    def _unit_changed(self, key, options, text):
        current, _ = self._read_metric(key)            # keep what's typed, converted
        self.units[key] = next(k for k, v in options.items() if v == text)
        self._make_inputs(key, current)
        self.data.update_profile(units=dict(self.units))

    def _read_metric(self, key):
        """(value in cm / kg, error message). Blank inches or pounds count as 0."""
        low, high, name, unit = LIMITS[key]
        raws = [e.get().strip() for e in self.inputs[key]]
        if not raws[0]:
            return None, f"Please enter your {name.lower()}."
        try:
            numbers = [float(r) if r else 0.0 for r in raws]
            if key == "height" and self.units["height"] == "ft":
                value = ft_in_to_cm(*numbers)
            elif key == "weight" and self.units["weight"] == "st":
                value = st_lb_to_kg(*numbers)
            else:
                value = numbers[0]
        except ValueError:
            return None, f"{name} must be a number."
        if not low <= value <= high:
            if key == "height" and self.units["height"] == "ft":
                return None, f"Height must be between {format_height(low, 'ft')} and {format_height(high, 'ft')}."
            if key == "weight" and self.units["weight"] == "st":
                return None, f"Weight must be between {format_weight(low, 'st')} and {format_weight(high, 'st')}."
            return None, f"{name} must be between {low} and {high} {unit}."
        return value, ""

    def _show_exercises(self, weight):
        for w in self.exercise_list.winfo_children():
            w.destroy()
        for i, ex in enumerate(self.routine.exercises):
            row = ctk.CTkFrame(self.exercise_list, fg_color=t.SUBTLE, corner_radius=10)
            row.grid(row=i, column=0, sticky="we", pady=3)
            row.grid_columnconfigure(0, weight=1)
            label(row, f"{ex.kind} · {ex.intensity}", 13, "bold").grid(row=0, column=0, sticky="w", padx=12, pady=(8, 0))
            kcal = f" · {ex.kcal_per_session(weight)} kcal each" if weight else ""
            label(row, f"{ex.sessions_per_week}× a week · {ex.minutes} min{kcal}", 12, color=t.MUTED).grid(
                row=1, column=0, sticky="w", padx=12, pady=(0, 8))
            small_button(row, "Edit", lambda i=i: self._edit_exercise(i)).grid(row=0, column=1, rowspan=2, padx=10)
        if not self.routine.exercises:
            label(self.exercise_list, "No regular exercise added.", 13, color=t.MUTED).grid(row=0, column=0, sticky="w", pady=4)

    def _add_exercise(self):
        ExerciseDialog(self, None, self._weight(), self._exercise_saved)

    def _edit_exercise(self, index):
        ExerciseDialog(self, self.routine.exercises[index], self._weight(),
                       lambda ex: self._exercise_saved(ex, index))

    def _exercise_saved(self, exercise, index=None):
        """exercise=None with an index removes that exercise."""
        if index is not None:
            self.routine.remove(index)
        if exercise is not None:
            items = self.routine.exercises
            items.insert(index if index is not None else len(items), exercise)
            self.routine = ExerciseRoutine(self.routine.lifestyle, items)
        self.calculate(save=True)

    # ---------- the calculation ----------
    def _read_inputs(self):
        values = {}
        for key in LIMITS:
            value, error = self._read_metric(key)
            if value is None:
                return None, error
            values[key] = value
        values["age"] = int(values["age"])
        return values, ""

    def _clear(self, message):
        for card in (self.bmr_card, self.exercise_card, self.keep_card):
            card.set("–")
        self.target.configure(text="–")
        self.change.configure(text="")
        self.range_title.configure(text="")
        self._range = None
        self._draw_range()
        for tile in self.limit_tiles.values():
            tile.configure(text="–")
        self.protein.grid_remove()
        self._note(message)

    def _note(self, text):
        if text:
            self.note_text.configure(text=text)
            self.note.grid(row=2, column=0, sticky="we", padx=22, pady=(14, 0))
        else:
            self.note.grid_remove()

    def calculate(self, save=False):
        values, error = self._read_inputs()
        self.routine.lifestyle = self.lifestyle.get()
        self._show_exercises(values["weight"] if values else self._weight())
        if not values:
            self._clear(error)
            return
        gender = self.gender.get().lower()
        h, w, age = values["height"], values["weight"], values["age"]
        base = estimate_maintenance_with_routine(gender, w, h, age, self.routine)
        self.bmi.configure(text=f"BMI  {base['bmi']}")
        self.bmr_card.set(fmt(base["bmr"]))
        self.exercise_card.set(fmt(base["exercise"]))
        self.keep_card.set(fmt(base["maintenance"]))

        low, high = self.routine.protein_range_g(w)
        self.protein_g.configure(text=f"{low}–{high} g" if low != high else f"{low} g")
        if (low, high) == tuple(round(x * w) for x in PROTEIN_ACTIVE):
            n = self.routine.strength_sessions()
            why = (f"you strength-train {n} times a week" if n >= 2
                   else f"you exercise {self.routine.minutes_per_week()} minutes a week")
            text = f"protein a day suggested - {why} (1.4–2.0 g per kg)."
        else:
            text = "protein a day suggested - the general guide for adults (0.8 g per kg)."
        self.protein_text.configure(text=text + " Every meal shows its protein so you can keep track.")
        self.protein.grid()

        goal = dict(GOALS)[self.goal.get()]
        allowed, message = goal_allowed(goal, base["bmi"])
        if not allowed:
            self.target.configure(text="–")
            self.change.configure(text="")
            self._range = None
            self._draw_range()
            for tile in self.limit_tiles.values():
                tile.configure(text="–")
            self._note(message)
            return
        paces = GOAL_PACES[goal]
        pace_label, change = paces[0]
        if self.pace is not None:
            pace_label, change = next((n, c) for n, c in paces if short_pace(n) == self.pace.get())
        result = calculate_goal_target(gender, base["maintenance"], base["bmi"], goal, change)
        per_meal = meal_limits(result["target"])

        self.target.configure(text=fmt(result["target"]))
        kg = result["weekly_change_kg"]
        self.change.configure(text="Keeps your weight the same" if not kg
                              else f"About {'+' if kg > 0 else '−'}{abs(kg):.2f} kg a week")
        self.range_title.configure(text=f"Safe range for you: {fmt(result['minimum'])} – {fmt(result['maximum'])} kcal")
        self._range = (result["minimum"], result["maximum"], result["target"], base["maintenance"])
        self._draw_range()
        for meal, tile in self.limit_tiles.items():
            tile.configure(text=f"{per_meal[meal]} kcal")

        requested = base["maintenance"] + change
        notes = [message] if message else []
        pace_word = short_pace(pace_label).lower()
        if result["target"] > requested:
            notes.append(f"A {pace_word} pace would take you to {fmt(requested)} kcal, so your target was raised to "
                         f"your safe minimum - never more than 25% below what keeps your weight.")
        elif result["target"] < requested:
            notes.append(f"A {pace_word} pace would take you to {fmt(requested)} kcal, so your target was lowered "
                         f"to your safe maximum.")
        self._note(" ".join(notes))

        if save:
            self.data.update_profile(
                units=dict(self.units), gender=gender, height_cm=h, weight_kg=w, age=age, activity=self.routine.lifestyle,
                routine=self.routine.to_dict(), exercise_kcal=base["exercise"], protein_g=[low, high],
                bmi=base["bmi"], maintenance=base["maintenance"], goal=goal, pace=pace_label,
                daily_limit=result["target"], safe_min=result["minimum"], safe_max=result["maximum"],
                meal_limits=per_meal)
            self.app.refresh_sidebar()
            self.app.toast.show(f"Saved - your daily target is {fmt(result['target'])} kcal")

    def _draw_range(self):
        c = self.range_bar
        c.delete("all")
        if not self._range:
            return
        width = max(c.winfo_width(), 200)
        low, high, target, keep = self._range
        x = lambda v: 4 + (width - 8) * (v - low) / max(high - low, 1)
        c.create_line(4, 10, width - 4, 10, fill="#D6E9DE", width=10, capstyle="round")
        for value, colour in ((keep, t.TEXT_2), (target, t.ACCENT_DARK)):
            c.create_line(x(value), 2, x(value), 18, fill=colour, width=3)
        c.create_text(x(target), 34, text="Your target", fill=t.MUTED, font=t.font(11),
                      anchor="w" if x(target) < 60 else "e" if x(target) > width - 60 else "center")
        if abs(x(keep) - x(target)) > 90 and x(keep) < width - 70:
            c.create_text(x(keep), 34, text="Keeps weight", fill=t.MUTED, font=t.font(11))
        if x(target) < width - 90:
            c.create_text(width - 4, 34, text="Max", fill=t.MUTED, font=t.font(11), anchor="e")


class ExerciseDialog(Dialog):
    """Add or edit one type of exercise."""

    def __init__(self, parent, exercise, weight, on_save):
        super().__init__(parent, "Edit exercise" if exercise else "Add exercise", 460, 470)
        self.weight = weight
        self.on_save = on_save
        self.grid_columnconfigure(0, weight=1)
        label(self, "Edit exercise" if exercise else "Add exercise", 18, "bold").grid(
            row=0, column=0, sticky="w", padx=24, pady=(22, 12))

        field(self, "Type of exercise").grid(row=1, column=0, sticky="w", padx=24)
        kind = exercise.kind if exercise else "Weight training"
        self.kind = option_menu(self, list(EXERCISE_TYPES), kind, self._kind_changed, width=410)
        self.kind.grid(row=2, column=0, sticky="we", padx=24, pady=(4, 12))
        field(self, "How hard").grid(row=3, column=0, sticky="w", padx=24)
        self.intensity = option_menu(self, list(EXERCISE_TYPES[kind]),
                                     exercise.intensity if exercise else None, lambda _: self._estimate(), width=410)
        self.intensity.grid(row=4, column=0, sticky="we", padx=24, pady=(4, 12))

        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=5, column=0, sticky="we", padx=24)
        row.grid_columnconfigure((0, 1), weight=1)
        field(row, "Times a week").grid(row=0, column=0, sticky="w")
        field(row, "Minutes each time").grid(row=0, column=1, sticky="w", padx=(12, 0))
        self.sessions = option_menu(row, [str(n) for n in range(1, Exercise.MAX_SESSIONS + 1)],
                                    str(exercise.sessions_per_week if exercise else 3), lambda _: self._estimate(), width=190)
        self.sessions.grid(row=1, column=0, sticky="we", pady=(4, 0))
        self.minutes = entry(row, exercise.minutes if exercise else 45, width=190)
        self.minutes.grid(row=1, column=1, sticky="we", padx=(12, 0), pady=(4, 0))
        self.minutes.bind("<KeyRelease>", lambda _: self._estimate())

        self.estimate = label(self, "", 13, color=t.ACCENT_DARK, wrap=410)
        self.estimate.grid(row=6, column=0, sticky="w", padx=24, pady=(14, 0))
        self.error = label(self, "", 13, color=t.ORANGE_DARK)
        self.error.grid(row=7, column=0, sticky="w", padx=24)

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=8, column=0, sticky="we", padx=24, pady=(16, 22))
        if exercise:
            ctk.CTkButton(buttons, text="Remove", fg_color="transparent", hover_color=t.ORANGE_SOFT,
                          text_color=t.ORANGE_DARK, font=t.font(13, "bold"), width=80, height=38,
                          command=self._remove).pack(side="left")
        primary_button(buttons, "Save", self._save, width=100).pack(side="right")
        secondary_button(buttons, "Cancel", self.destroy, width=100).pack(side="right", padx=(0, 10))
        self._estimate()

    def _kind_changed(self, kind):
        options = list(EXERCISE_TYPES[kind])
        self.intensity.configure(values=options)
        self.intensity.set(options[0])
        self._estimate()

    def _build(self):
        try:
            minutes = int(self.minutes.get())
        except ValueError:
            raise ValueError("Minutes must be a whole number.")
        return Exercise(self.kind.get(), self.intensity.get(), int(self.sessions.get()), minutes)

    def _estimate(self):
        try:
            ex = self._build()
        except ValueError as error:
            self.estimate.configure(text="")
            self.error.configure(text=str(error))
            return
        self.error.configure(text="")
        if self.weight:
            self.estimate.configure(text=f"About {ex.kcal_per_session(self.weight)} kcal each time, "
                                         f"{fmt(ex.kcal_per_week(self.weight))} kcal a week (MET {ex.met:g}).")
        else:
            self.estimate.configure(text=f"MET {ex.met:g} - enter your weight to see the calories.")

    def _save(self):
        try:
            ex = self._build()
        except ValueError as error:
            self.error.configure(text=str(error))
            return
        self.destroy()
        self.on_save(ex)

    def _remove(self):
        self.destroy()
        self.on_save(None)
