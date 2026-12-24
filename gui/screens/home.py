"""Home: today's numbers, meals waiting for a rating, and this week's dinners."""

from datetime import date

import customtkinter as ctk

from calorie_calculator import GOAL_LABELS
from gui import theme as t
from gui.base import Screen
from gui.widgets import Card, StatCard, fmt, label, link_button, primary_button, secondary_button
from units import format_change, kg_to_st_lb

SHORT_GOALS = {"lose": "Lose weight", "maintain": "Keep my weight", "bulk": "Bulk up"}


class HomeScreen(Screen):
    title = "Home"

    def build(self):
        self.grid_rowconfigure(3, weight=1)
        top = ctk.CTkFrame(self, fg_color="transparent")
        top.grid(row=0, column=0, sticky="we", padx=36, pady=(28, 18))
        top.grid_columnconfigure(0, weight=1)
        self.date_label = label(top, "", 13, color=t.MUTED)
        self.date_label.grid(row=0, column=0, sticky="w")
        label(top, "Welcome back", 26, "bold").grid(row=1, column=0, sticky="w")
        buttons = ctk.CTkFrame(top, fg_color="transparent")
        buttons.grid(row=0, column=1, rowspan=2, sticky="e")
        secondary_button(buttons, "Find meals", lambda: self.app.show("find")).pack(side="left", padx=(0, 10))
        primary_button(buttons, "Plan a week", self._new_week, width=130).pack(side="left")

        stats = ctk.CTkFrame(self, fg_color="transparent")
        stats.grid(row=1, column=0, sticky="we", padx=36)
        for i in range(3):
            stats.grid_columnconfigure(i, weight=1, uniform="stats")
        self.target_card = StatCard(stats, "Daily target", unit="kcal")
        self.today_card = StatCard(stats, "Today's meals", unit="kcal")
        self.weight_card = StatCard(stats, "Weight", unit="kg")
        for i, card in enumerate((self.target_card, self.today_card, self.weight_card)):
            card.grid(row=0, column=i, sticky="nsew", padx=(0 if i == 0 else 8, 0 if i == 2 else 8))

        self.rate_bar = ctk.CTkFrame(self, fg_color=t.NOTE_BG, border_color=t.NOTE_BORDER, border_width=1,
                                     corner_radius=12)
        self.rate_bar.grid_columnconfigure(0, weight=1)
        self.rate_text = label(self.rate_bar, "", 14, "bold", t.ORANGE_DARK)
        self.rate_text.grid(row=0, column=0, sticky="w", padx=18, pady=(12, 0))
        label(self.rate_bar, "Rating them helps plan weeks you'll enjoy.", 13, color=t.TEXT_2).grid(
            row=1, column=0, sticky="w", padx=18, pady=(0, 12))
        ctk.CTkButton(self.rate_bar, text="Rate meals", fg_color=t.ORANGE, hover_color=t.ORANGE_DARK,
                      font=t.font(13, "bold"), corner_radius=10, height=36,
                      command=lambda: self.app.show("rate")).grid(row=0, column=1, rowspan=2, padx=18)

        self.week_card = Card(self)
        self.week_card.grid(row=3, column=0, sticky="nsew", padx=36, pady=(0, 28))
        self.week_card.grid_columnconfigure(0, weight=1)
        head = ctk.CTkFrame(self.week_card, fg_color="transparent")
        head.grid(row=0, column=0, sticky="we", padx=20, pady=(16, 8))
        head.grid_columnconfigure(0, weight=1)
        label(head, "This week's dinners", 16, "bold").grid(row=0, column=0, sticky="w")
        self.next_link = link_button(head, "", self._see_next)
        self.next_link.grid(row=0, column=1, padx=(0, 6))
        self.shop_link = link_button(head, "", lambda: self.app.show("shopping"))
        self.shop_link.grid(row=0, column=2, padx=(0, 6))
        link_button(head, "Open weekly plan", self._see_this).grid(row=0, column=3)
        self.rows = ctk.CTkFrame(self.week_card, fg_color="transparent")
        self.rows.grid(row=1, column=0, sticky="nsew", padx=20)
        self.rows.grid_columnconfigure(0, weight=1)
        self.summary = label(self.week_card, "", 13, color=t.TEXT_2, wrap=880)
        self.summary.grid(row=2, column=0, sticky="we", padx=20, pady=(10, 18))

    def _see_this(self):
        self.app.screens["week"].viewing = "this"
        self.app.show("week")

    def _see_next(self):
        screen = self.app.screens["week"]
        screen.viewing = "next" if self.data.next_week() else "this"
        if not self.data.next_week():
            screen.start_new = True
        self.app.show("week")

    def _new_week(self):
        self.app.screens["week"].start_new = True
        self.app.show("week")

    def refresh(self):
        today = date.today()
        self.date_label.configure(text=today.strftime("%A %d %B").replace(" 0", " "))
        profile = self.data.profile
        week = self.data.saved_week()

        # Daily target
        if "daily_limit" in profile:
            note = (f"{SHORT_GOALS.get(profile.get('goal'), GOAL_LABELS.get(profile.get('goal'), ''))}"
                    f"{', ' + profile['pace'].split(' (')[0].lower() + ' pace' if profile.get('goal') != 'maintain' and profile.get('pace') else ''}"
                    f" · safe range {fmt(profile.get('safe_min', 0))}–{fmt(profile.get('safe_max', 0))}")
            self.target_card.set(fmt(profile["daily_limit"]), "kcal", note)
        else:
            self.target_card.set("Not set", "", "Work out your target in My profile & target")

        # Today's meals: from this week's plan, or meals added from Find meals
        meals = []
        if week and week.day_index(today) is not None:
            meals = week.plan.day_meals(week.plan.days[week.day_index(today)])
        if not meals:
            meals = self.data.today().meals
        if meals:
            kcal = sum(m.get("calories", 0) for m in meals)
            protein = sum(m.get("protein", 0) for m in meals)
            self.today_card.set(fmt(kcal), "kcal", f"{protein} g protein · {len(meals)} meals planned")
        else:
            self.today_card.set("0", "kcal", "Nothing planned yet - try Find meals")

        # Weight
        log = self.data.weight_log()
        latest = log.latest()
        if latest:
            first = log.entries[0]
            since = date.fromisoformat(first["date"]).strftime("%d %b").lstrip("0")
            unit = "st" if profile.get("units", {}).get("weight") == "st" else "kg"
            note = (f"{format_change(log.change(), unit)} since {since}".replace("-", "−") if len(log) > 1
                    else "Your first entry")
            if unit == "st":
                stone, pounds = kg_to_st_lb(latest["weight_kg"])
                self.weight_card.set(f"{stone} st {pounds:g}", "lb", note)
            else:
                self.weight_card.set(f"{latest['weight_kg']:g}", "kg", note)
        else:
            self.weight_card.set("–", "kg", "Log your weight in My charts")

        # Meals to rate
        count = self.data.unrated_count()
        if count:
            self.rate_text.configure(text=f"{count} meal{'s' if count != 1 else ''} from last week "
                                          f"{'are' if count != 1 else 'is'} waiting for a rating.")
            self.rate_bar.grid(row=2, column=0, sticky="we", padx=36, pady=(16, 16))
        else:
            self.rate_bar.grid_forget()
        self.week_card.grid_configure(pady=(16 if not count else 0, 28))

        self._show_week(week, today)

    def _show_week(self, week, today):
        for w in self.rows.winfo_children():
            w.destroy()
        upcoming = self.data.next_week()
        if upcoming:
            when = upcoming.start.strftime("%a %d %b").replace(" 0", " ")
            self.next_link.configure(text=f"Next week from {when}")
        elif week:
            self.next_link.configure(text="Plan next week ahead")
        else:
            self.next_link.configure(text="")
        if not week or not week.is_current(today):
            label(self.rows, "You haven't planned this week yet.", 14, color=t.TEXT_2).grid(
                row=0, column=0, columnspan=4, sticky="w", pady=(6, 10))
            primary_button(self.rows, "Plan a week", self._new_week, width=130).grid(
                row=1, column=0, columnspan=4, sticky="w", pady=(0, 10))
            self.shop_link.configure(text="")
            self.summary.configure(text="")
            return
        from shopping_list import ShoppingList
        plan = week.plan
        self.shop_link.configure(text=f"Shopping list · {len(ShoppingList(plan).items)} items")
        now = week.day_index(today)
        for i, day in enumerate(plan.days):
            bg = t.ACCENT_SOFT if i == now else t.SUBTLE
            row = ctk.CTkFrame(self.rows, fg_color=bg, corner_radius=8, height=38)
            row.grid(row=i, column=0, columnspan=4, sticky="we", pady=1)
            row.grid_columnconfigure(1, weight=1)
            label(row, week.day_name(i)[:3], 13, "bold", t.MUTED, width=50).grid(row=0, column=0, padx=(14, 6), pady=5)
            label(row, day["dinner"]["name"], 14, "bold" if i == now else "normal").grid(row=0, column=1, sticky="w")
            if plan.is_leftover(i, "dinner"):
                ctk.CTkLabel(row, text="Leftovers", fg_color=t.CARD, corner_radius=8, text_color=t.MUTED,
                             font=t.font(11, "bold"), padx=8, height=22).grid(row=0, column=2, padx=8)
            label(row, f"{day['dinner']['calories']} kcal", 13, color=t.MUTED).grid(row=0, column=3, padx=(6, 14))
        # The first two sentences fit under the dinners; the whole summary is on the Weekly plan screen
        sentences = week.summary.split(". ")
        short = ". ".join(sentences[:2]) + ("." if len(sentences) > 2 else "")
        self.summary.configure(text=short)
