"""Weekly plan: choose settings, review the week (swap meals, new snacks), then accept it."""

import threading
from datetime import date, timedelta

import customtkinter as ctk

from gui import theme as t
from gui.base import Screen
from gui.widgets import (Banner, Card, Dialog, ask_yes_no, entry, field, fmt, label, option_menu, primary_button,
                         secondary_button, segmented, small_button)
from kosher import KOSHER_DISCLAIMER, MEAT_SWAP, dairy_swaps
from meal_planner import DIETS, WHY_REJECTED
from plan_store import SavedWeek
from summary import generate_week_summary
from weekly_plan import MAIN_MEALS, EveryDayDifferent, SomeRepeats, WeeklyPlanner

VARIETY = ["A different meal every day", "Some repeats (leftovers)"]


def day_text(d):
    """date(2026, 12, 29) -> 'Tuesday 29 December'."""
    return d.strftime("%A %d %B").replace(" 0", " ")


def plural(word, n):
    return word if n == 1 else word + ("es" if word.endswith("ch") else "s")


def schedule_text(schedule):
    if isinstance(schedule, SomeRepeats):
        return ", ".join(f"{schedule.distinct_meals(m)} {plural(m, schedule.distinct_meals(m))}" for m in MAIN_MEALS)
    return "a different meal every day"


class WeeklyPlanScreen(Screen):
    title = "Weekly plan"
    needs_meals = True
    start_new = False          # set by other screens to open straight on "Plan a week"
    replace_mode = False       # True: the new week starts today and replaces this week
    viewing = "this"           # which saved week is shown: "this" or "next"
    planner = plan = None
    plan_start = None

    def build(self):
        self.grid_rowconfigure(1, weight=1)
        self.view = None

    def refresh(self):
        week, upcoming = self.data.saved_week(), self.data.next_week()
        if self.start_new:
            self.start_new = False
            self.planner = self.plan = None
            self.show_setup()
        elif self.plan is not None:
            self.show_review()
        elif self.viewing == "next" and upcoming:
            self.show_saved(upcoming, "next")
        elif week:
            self.viewing = "this"
            self.show_saved(week, "this")
        else:
            self.show_setup()

    def _clear_screen(self):
        for w in self.winfo_children():
            w.destroy()

    # ================= 1. settings =================
    def show_setup(self):
        self._clear_screen()
        self.grid_rowconfigure(1, weight=0)        # settings sit at the top; space goes below
        self.grid_rowconfigure(9, weight=1)
        current, upcoming = self.data.saved_week(), self.data.next_week()
        self.header("Plan a week", "Your favourites, ratings and foods to avoid are used automatically.",
                    [("Build my week", self.build_week, True)])
        card = Card(self)
        card.grid(row=1, column=0, sticky="nw", padx=36)
        card.grid_columnconfigure((0, 1), weight=1, uniform="c")
        pad = dict(padx=22, sticky="w")

        field(card, "Daily calories per person").grid(row=0, column=0, pady=(20, 4), **pad)
        self.target = entry(card, self.data.daily_target, width=200)
        self.target.grid(row=1, column=0, **pad)
        p = self.data.profile
        hint = (f"Your safe range is {fmt(p['safe_min'])}–{fmt(p['safe_max'])} kcal" if "safe_min" in p
                else "Work out your own target in My profile & target")
        label(card, hint, 12, color=t.MUTED).grid(row=2, column=0, **pad)
        field(card, "Diet").grid(row=0, column=1, pady=(20, 4), **pad)
        self.diet = option_menu(card, [d.capitalize() for d in DIETS], self.data.diet.capitalize(), width=220)
        self.diet.grid(row=1, column=1, **pad)

        field(card, "How much variety?").grid(row=3, column=0, columnspan=2, pady=(18, 4), **pad)
        self.variety = segmented(card, VARIETY, command=lambda _: self._variety_changed(), value=VARIETY[1])
        self.variety.grid(row=4, column=0, columnspan=2, **pad)
        self.repeats = ctk.CTkFrame(card, fg_color="transparent")
        label(self.repeats, "Different recipes over the 7 days - each is cooked once and eaten on following days:",
              12, color=t.MUTED).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 4))
        self.counts = {}
        for i, meal in enumerate(MAIN_MEALS):
            box = ctk.CTkFrame(self.repeats, fg_color="transparent")
            box.grid(row=1, column=i, sticky="w", padx=(0, 14))
            label(box, plural(meal, 2).capitalize(), 12, "bold", t.TEXT_2).pack(anchor="w")
            menu = option_menu(box, [str(n) for n in range(1, 8)], str(SomeRepeats.DEFAULTS[meal]), width=110)
            menu.pack(anchor="w")
            self.counts[meal] = menu
        self._variety_changed()

        field(card, "How many people are you cooking for?").grid(row=6, column=0, columnspan=2, pady=(18, 4), **pad)
        self.people = option_menu(card, [str(n) for n in range(1, 21)], str(p.get("household_size", 1)), width=110)
        self.people.grid(row=7, column=0, **pad)
        label(card, "Calories are per person - the plan says how many servings to cook.", 12,
              color=t.MUTED).grid(row=8, column=0, columnspan=2, pady=(2, 20), **pad)

        # With a week already planned, choose: plan ahead (keeps it) or start again today (replaces it)
        self.starts = {}
        if current:
            nxt = self.data.weeks().next_start()
            ahead = f"Next week, from {nxt.strftime('%a %d %b').replace(' 0', ' ')}" + (" (replans it)" if upcoming else "")
            self.starts = {ahead: "next", "Today (replaces this week)": "today"}
            field(card, "When should it start?").grid(row=9, column=0, columnspan=2, pady=(0, 4), **pad)
            self.when = segmented(card, list(self.starts), value=list(self.starts)[1 if self.replace_mode else 0])
            self.when.grid(row=10, column=0, columnspan=2, pady=(0, 6), **pad)
            label(card, f"This week's plan runs until {day_text(current.end)}. Planning next week keeps it as it is.",
                  12, color=t.MUTED).grid(row=11, column=0, columnspan=2, pady=(0, 20), **pad)
        self.replace_mode = False

        self.status = label(self, "", 13, color=t.ORANGE_DARK, wrap=800)
        self.status.grid(row=2, column=0, sticky="w", padx=36, pady=(12, 0))
        pending = self.data.unrated_count()
        if pending:
            bar = Banner(self, "", f"You have {pending} eaten meal{'s' if pending > 1 else ''} to rate. Rating them "
                         "first helps your new week learn what you like.", t.NOTE_BG, wrap=640)
            bar.grid(row=3, column=0, sticky="w", padx=36, pady=(12, 0))
            ctk.CTkButton(bar, text="Rate meals", fg_color=t.ORANGE, hover_color=t.ORANGE_DARK, height=32,
                          font=t.font(12, "bold"), command=lambda: self.app.show("rate")).grid(row=0, column=1, padx=12)

    def _variety_changed(self):
        if self.variety.get() == VARIETY[1]:
            self.repeats.grid(row=5, column=0, columnspan=2, sticky="w", padx=22, pady=(10, 0))
        else:
            self.repeats.grid_remove()

    def build_week(self):
        try:
            target = int(self.target.get())
        except ValueError:
            self.status.configure(text="Please enter the daily calories as a whole number.")
            return
        p = self.data.profile
        low, high = p.get("safe_min"), p.get("safe_max")
        if low and high and not low <= target <= high:
            safe = min(max(target, low), high)
            self.status.configure(text=f"{fmt(target)} kcal is outside your safe range, so {fmt(safe)} kcal is used.")
            target = safe
        elif not 1000 <= target <= 5000:
            self.status.configure(text="Please choose between 1,000 and 5,000 kcal a day.")
            return
        diet = self.diet.get().lower()
        schedule = (EveryDayDifferent() if self.variety.get() == VARIETY[0]
                    else SomeRepeats({m: int(menu.get()) for m, menu in self.counts.items()}))
        people = int(self.people.get())
        self.data.update_profile(household_size=people)
        self.diet_choice = diet
        self.plan_ahead = bool(self.starts) and self.starts[self.when.get()] == "next"
        self.plan_start = self.data.weeks().next_start() if self.plan_ahead else date.today()
        self.header_buttons["Build my week"].configure(state="disabled", text="Planning...")
        result = {}

        def work():
            try:
                recommender = self.data.recommender()
                planner = WeeklyPlanner(self.data.pools(diet, recommender), target, schedule, recommender,
                                        kosher=diet == "kosher")
                plan = planner.build()
                plan.people = people
                result.update(planner=planner, plan=plan)
            except ValueError as error:
                result["error"] = str(error)

        threading.Thread(target=work, daemon=True).start()
        self._wait(result)

    def _wait(self, result):
        if not result:
            self.after(150, lambda: self._wait(result))
            return
        if "error" in result:
            self.header_buttons["Build my week"].configure(state="normal", text="Build my week")
            self.status.configure(text=result["error"])
            return
        self.planner, self.plan = result["planner"], result["plan"]
        self._new_summary()
        self.show_review()

    def _new_summary(self):
        self.summary = generate_week_summary(self.plan, self.planner.preferences, self.data.profile)

    # ================= 2. review =================
    def show_review(self):
        self._clear_screen()
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(9, weight=0)
        plan = self.plan
        self.header("Review next week" if getattr(self, "plan_ahead", False) else "Review your week",
                    f"From {day_text(self.plan_start)} · {fmt(plan.target)} kcal a day · {schedule_text(plan.schedule)} · cooking for {plan.people} · "
                    f"{len([m for m in plan.unique_recipes() if m['type'] != 'snack'])} recipes to cook · "
                    "click a meal to swap it",
                    [("New week", self.new_week, False), ("Accept week", self.accept, True)])
        self._week_grid(plan, self.plan_start, editable=True, recommender=self.planner.preferences)
        Banner(self, "Your week:", self.summary, wrap=1000).grid(row=2, column=0, sticky="we", padx=36, pady=(12, 24))

    def new_week(self):
        self.header_buttons["New week"].configure(state="disabled", text="Planning...")
        result = {}

        def work():
            try:
                plan = self.planner.build()
                plan.people = self.plan.people
                result.update(planner=self.planner, plan=plan)
            except ValueError as error:
                result["error"] = str(error)

        threading.Thread(target=work, daemon=True).start()

        def wait():
            if not result:
                self.after(150, wait)
            elif "error" in result:
                self.app.toast.show(result["error"])
                self.show_review()
            else:
                self.plan = result["plan"]
                self._new_summary()
                self.show_review()
        wait()

    def accept(self):
        if getattr(self.plan, "edited", False):
            self._new_summary()
        store = self.data.weeks()
        current, upcoming = store.current(), store.upcoming()
        ahead = getattr(self, "plan_ahead", False)
        if ahead and upcoming:
            if not ask_yes_no(self, "Replace next week's plan?",
                              f"You've already planned the week from {day_text(upcoming.start)}. "
                              "Accepting this one replaces it.", "Replace it", "Cancel"):
                return
        elif not ahead and current:
            moved = (f" Next week's plan moves to start {day_text(date.today() + timedelta(days=7))}."
                     if upcoming else "")
            if not ask_yes_no(self, "Replace this week?",
                              f"Your week from {day_text(current.start)} is replaced from today. Meals from "
                              "earlier days stay in your food history; the rest of that week is taken out." + moved,
                              "Replace it", "Cancel"):
                return
        add = ask_yes_no(self, "Add to your food history?",
                         ("Add this week's meals to your food history? This lets you rate them once you've eaten "
                          "them, and fills in your charts."), "Add them", "Not now")
        week = SavedWeek(self.plan, self.plan_start, getattr(self, "diet_choice", "any"), self.summary)
        history = self.data.history()
        if ahead:
            store.accept_next_week(week, history, add)
        else:
            store.accept_this_week(week, history, add)
        history.save()
        self.planner = self.plan = None
        self.viewing = "next" if ahead else "this"
        self.app.toast.show(("Next week is saved" if ahead else "Your week is saved") + " - the shopping list is ready")
        self.refresh()

    # ================= 3. the saved week =================
    def show_saved(self, week, which="this"):
        self._clear_screen()
        self.grid_rowconfigure(1, weight=1)
        self.grid_rowconfigure(9, weight=0)
        plan = week.plan
        upcoming = self.data.next_week() if which == "this" else week
        if which == "this":
            buttons = [("Replace this week", self._replace, False),
                       ("See next week", lambda: self._view("next"), False) if upcoming
                       else ("Plan next week", self._start_new, False)]
        else:
            buttons = [("See this week", lambda: self._view("this"), False), ("Replan next week", self._start_new, False)]
        buttons.append(("Shopping list", lambda: self._shopping(which), True))
        self.header("This week" if which == "this" else "Next week",
                    f"{day_text(week.start)} to {day_text(week.end)} · {fmt(plan.target)} kcal a day · "
                    f"{schedule_text(plan.schedule)} · cooking for {plan.people}", buttons)
        self._week_grid(plan, week.start, editable=False, recommender=self.data.recommender(cooldowns=False),
                        today=week.day_index())
        Banner(self, "Your week:", week.summary, wrap=1000).grid(row=2, column=0, sticky="we", padx=36, pady=(12, 24))

    def _start_new(self):
        """Plan a week: with a week already planned, the new one goes after it unless the user says otherwise."""
        self.start_new = True
        self.refresh()

    def _replace(self):
        self.replace_mode = True
        self._start_new()

    def _view(self, which):
        self.viewing = which
        self.refresh()

    def _shopping(self, which):
        self.app.screens["shopping"].which = which
        self.app.show("shopping")

    # ================= the week table =================
    def _week_grid(self, plan, start, editable, recommender, today=None):
        # Scrolls if the window is too short, so rows are never squashed
        card = ctk.CTkScrollableFrame(self, fg_color=t.CARD, corner_radius=14, border_width=1, border_color=t.BORDER)
        card.grid(row=1, column=0, sticky="nsew", padx=36)
        card.grid_columnconfigure((1, 2, 3, 4), weight=1, uniform="meals")
        card.grid_columnconfigure(0, minsize=120)
        for c, head in enumerate(("Day", "Breakfast", "Lunch", "Dinner", "Snacks")):
            label(card, head, 12, "bold", t.MUTED).grid(row=0, column=c, sticky="w", padx=(16 if c == 0 else 4, 4), pady=(12, 4))
        for i, day in enumerate(plan.days):
            when = start + timedelta(days=i)
            box = ctk.CTkFrame(card, fg_color=t.ACCENT_SOFT if i == today else "transparent", corner_radius=8)
            box.grid(row=i + 1, column=0, sticky="nsew", padx=(10, 4), pady=3)
            label(box, when.strftime("%A"), 13, "bold").pack(anchor="w", padx=6, pady=(6, 0))
            label(box, f"{fmt(plan.day_total(i))} kcal · {plan.day_total(i, 'protein')} g", 11,
                  color=t.MUTED).pack(anchor="w", padx=6)
            for c, meal_type in enumerate(MAIN_MEALS, start=1):
                self._cell(card, plan, i, meal_type, c, editable, recommender)
            self._snack_cell(card, plan, i, editable)
        last = len(plan.days) + 1
        notes = []
        if plan.kosher:
            notes.append("Kosher: " + KOSHER_DISCLAIMER)
        if notes:
            label(card, "  ".join(notes), 11, color=t.ORANGE_DARK, wrap=1000).grid(
                row=last, column=0, columnspan=5, sticky="w", padx=16, pady=(4, 10))
        else:
            card.grid_rowconfigure(last, minsize=8)

    def _cell(self, card, plan, i, meal_type, column, editable, recommender):
        meal = plan.days[i][meal_type]
        leftover = plan.is_leftover(i, meal_type)
        can_swap = editable and not leftover
        bg = t.LEFTOVER if leftover else t.CELL
        cell = ctk.CTkFrame(card, fg_color=bg, corner_radius=8)
        cell.grid(row=i + 1, column=column, sticky="nsew", padx=3, pady=3)
        name = label(cell, meal["name"], 12, "bold", t.MUTED if leftover else t.TEXT, wrap=165)
        name.pack(anchor="w", padx=10, pady=(6, 0))
        bits = [f"{meal['calories']} kcal"]
        stars = recommender.stars(meal) if recommender else None
        if stars and stars >= 4:
            bits.append(f"you rated it {stars}/5")
        if leftover:
            bits.append("leftovers")
        else:
            servings = plan.servings_to_cook(i, meal_type)
            if servings > 1:
                bits.append(f"cook {servings} servings")
        if plan.kosher:
            bits.append(meal.get("kosher", ""))
        meta = label(cell, " · ".join(bits), 11, color=t.ACCENT_DARK if stars and stars >= 4 else t.MUTED, wrap=165)
        meta.pack(anchor="w", padx=10, pady=(0, 6))
        if plan.kosher and meal.get("kosher") == MEAT_SWAP and not leftover:
            swaps = "; ".join(f"{a} → {b}" for a, b in dairy_swaps(meal.get("ingredients", [])))
            label(cell, "Swap " + swaps, 11, color=t.ORANGE_DARK, wrap=165).pack(anchor="w", padx=10, pady=(0, 6))
        if can_swap:
            for w in (cell, name, meta):
                w.bind("<Button-1>", lambda _, d=i, m=meal_type: self.swap_dialog(d, m))
                w.bind("<Enter>", lambda _: cell.configure(fg_color=t.ACCENT_SOFT))
                w.bind("<Leave>", lambda _: cell.configure(fg_color=bg))
                w.configure(cursor="hand2")

    def _snack_cell(self, card, plan, i, editable):
        snacks = plan.days[i]["snacks"]
        cell = ctk.CTkFrame(card, fg_color="transparent")
        cell.grid(row=i + 1, column=4, sticky="nsew", padx=(3, 10), pady=3)
        text = " · ".join(s["name"] for s in snacks) or "No snack fits"
        label(cell, text, 12, color=t.TEXT_2, wrap=165).pack(anchor="w", pady=(6, 0))
        kcal = sum(s["calories"] for s in snacks)
        row = ctk.CTkFrame(cell, fg_color="transparent")
        row.pack(anchor="w", fill="x")
        label(row, f"{kcal} kcal" if snacks else "", 11, color=t.MUTED).pack(side="left")
        if editable:
            small_button(row, "New snacks", lambda d=i: self.new_snacks(d), width=84).pack(side="right", padx=(4, 0))

    def new_snacks(self, day):
        old = [s["name"] for s in self.plan.days[day]["snacks"]]
        self.planner.refit_snacks(self.plan, day, avoid=old)
        self.show_review()

    # ================= swapping a meal =================
    def swap_dialog(self, day, meal_type):
        SwapDialog(self, day, meal_type)


class SwapDialog(Dialog):
    def __init__(self, screen, day, meal_type):
        super().__init__(screen, "Swap a meal", 640, 690)
        self.screen, self.day, self.meal_type = screen, day, meal_type
        self.planner, self.plan = screen.planner, screen.plan
        self.current = self.plan.days[day][meal_type]
        self.seen = set()
        self.selected = None
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(3, weight=1)

        start = screen.plan_start or date.today()
        when = (start + timedelta(days=day)).strftime("%A")
        label(self, f"Swap {when}'s {meal_type}", 19, "bold").grid(row=0, column=0, sticky="w", padx=24, pady=(22, 4))
        shared = self.plan.days_with(meal_type, self.current)
        if len(shared) > 1:
            others = [(start + timedelta(days=d)).strftime("%A") for d in shared if d != day]
            text = (f"{self.current['name']} ({self.current['calories']} kcal) is also {', '.join(others)}'s "
                    f"leftovers - swapping changes {'both days' if len(shared) == 2 else 'all these days'}.")
        else:
            text = f"Instead of {self.current['name']} ({self.current['calories']} kcal):"
        label(self, text, 13, color=t.TEXT_2, wrap=590).grid(row=1, column=0, sticky="w", padx=24)
        room = self.planner.calorie_room(self.plan, day, meal_type)
        label(self, f"Up to {fmt(room)} kcal fits {'every day it is eaten' if len(shared) > 1 else 'this day'} · "
              "your diet and foods to avoid are already applied", 12, color=t.MUTED, wrap=590).grid(
            row=2, column=0, sticky="w", padx=24, pady=(4, 10))

        self.options = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.options.grid(row=3, column=0, sticky="nsew", padx=18)
        self.options.grid_columnconfigure(0, weight=1)
        self.more = small_button(self, "Show 5 more", self._load, width=110)
        self.more.grid(row=4, column=0, sticky="w", padx=24, pady=(6, 0))

        label(self, f"Why don't you want {self.current['name']}?", 13, "bold", t.TEXT_2, wrap=590).grid(
            row=5, column=0, sticky="w", padx=24, pady=(14, 4))
        self.reasons = {"Just not this week": None, "Not for a while (2/5)": 2, "Never again (1/5)": 1}
        assert [s for _, s in WHY_REJECTED] == list(self.reasons.values())
        self.reason = segmented(self, list(self.reasons))
        self.reason.grid(row=6, column=0, sticky="w", padx=24)

        buttons = ctk.CTkFrame(self, fg_color="transparent")
        buttons.grid(row=7, column=0, sticky="e", padx=24, pady=18)
        secondary_button(buttons, "Keep it", self.destroy).pack(side="left", padx=(0, 10))
        self.go = primary_button(buttons, "Swap in", self._swap, width=220)
        self.go.pack(side="left")
        self._load()

    def _load(self):
        for w in self.options.winfo_children():
            w.destroy()
        found = self.planner.alternatives(self.plan, self.day, self.meal_type, n=5, exclude=self.seen)
        self.seen |= {m["name"] for m in found}
        self.found = found
        if not found:
            label(self.options, f"No other {self.meal_type}s fit this day's calories, your diet and foods to avoid.",
                  13, color=t.TEXT_2, wrap=560).grid(row=0, column=0, sticky="w", pady=8)
            self.go.configure(state="disabled", text="Swap in")
            self.more.configure(state="disabled")
            return
        self._select(found[0])

    def _select(self, meal):
        self.selected = meal
        for w in self.options.winfo_children():
            w.destroy()
        rec = self.planner.preferences
        for r, m in enumerate(self.found):
            on = m is meal
            box = ctk.CTkFrame(self.options, fg_color="#F2F8F4" if on else t.CARD, corner_radius=10,
                               border_color=t.ACCENT if on else t.BORDER, border_width=2 if on else 1)
            box.grid(row=r, column=0, sticky="we", pady=4)
            box.grid_columnconfigure(0, weight=1)
            widgets = [box, label(box, m["name"], 13, "bold", wrap=520)]
            widgets[1].grid(row=0, column=0, sticky="w", padx=14, pady=(8, 0))
            why = rec.reason(m) if hasattr(rec, "reason") else ""
            if why:
                widgets.append(label(box, why[:1].upper() + why[1:], 12, color=t.ACCENT_DARK, wrap=520))
                widgets[-1].grid(row=1, column=0, sticky="w", padx=14)
            widgets.append(label(box, f"{m['calories']} kcal · {m.get('protein', 0)} g protein", 12, color=t.MUTED))
            widgets[-1].grid(row=2, column=0, sticky="w", padx=14, pady=(0, 8))
            for w in widgets:
                w.bind("<Button-1>", lambda _, m=m: self._select(m))
                w.configure(cursor="hand2")
        name = meal["name"] if len(meal["name"]) <= 28 else meal["name"][:26] + "..."
        self.go.configure(state="normal", text=f"Swap in {name}")

    def _swap(self):
        if not self.selected:
            return
        stars = self.reasons[self.reason.get()]
        rec = self.planner.preferences
        if stars and getattr(rec, "ratings", None) is not None:
            rec.ratings.rate(self.current, stars)
            rec.ratings.save()
        self.planner.exclude_recipe(self.current["name"])
        self.planner.swap(self.plan, self.day, self.meal_type, self.selected)
        name = self.selected["name"]
        self.destroy()
        self.screen.show_review()
        self.screen.app.toast.show(f"Swapped in {name}" + (f" - rated the old one {stars}/5" if stars else ""))
