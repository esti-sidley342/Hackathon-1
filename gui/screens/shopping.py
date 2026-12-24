"""Shopping list for the saved week, with tick boxes that are remembered."""

import os
import sys
import tempfile
from tkinter import filedialog

import customtkinter as ctk

from gui import theme as t
from gui.base import Screen
from gui.widgets import Card, label, primary_button, segmented
from kosher import KOSHER_DISCLAIMER
from shopping_list import ShoppingList


class ShoppingScreen(Screen):
    title = "Shopping list"
    which = "this"             # "this" week's list or "next" week's (set by the Weekly plan screen)

    def build(self):
        self.grid_rowconfigure(2, weight=1)
        self.subtitle = self.header("Shopping list", "", [("Print", self.print_list, False),
                                                          ("Save as file", self.save_file, True)])
        self.switch_names = {"This week": "this", "Next week": "next"}
        self.switch = segmented(self, list(self.switch_names), command=self._switched)
        self.body = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.body.grid(row=2, column=0, sticky="nsew", padx=30, pady=(0, 24))
        for c in range(3):
            self.body.grid_columnconfigure(c, weight=1, uniform="cols")

    def refresh(self):
        for w in self.body.winfo_children():
            w.destroy()
        current, upcoming = self.data.saved_week(), self.data.next_week()
        if upcoming:              # both weeks planned: a switch between their lists
            self.switch.grid(row=1, column=0, sticky="w", padx=36, pady=(0, 12))
        else:
            self.switch.grid_remove()
            self.which = "this"
        if self.which == "next" and upcoming:
            self.week = upcoming
        else:
            self.which, self.week = "this", current or upcoming
        self.switch.set("Next week" if self.week is upcoming and upcoming else "This week")
        has = self.week is not None
        for b in self.header_buttons.values():
            b.configure(state="normal" if has else "disabled")
        if not has:
            self.subtitle.configure(text="Your shopping list appears here once you accept a weekly plan.")
            primary_button(self.body, "Plan a new week", self._plan, width=150).grid(row=0, column=0, sticky="w", padx=6)
            return
        self.shopping = ShoppingList(self.week.plan)
        sections = self.shopping.by_section()
        self.boxes = {}
        self._subtitle()

        # Spread the sections over three columns, keeping them in supermarket order
        total = sum(len(items) + 2 for items in sections.values())
        columns, size, col = [[], [], []], 0, 0
        for name, items in sections.items():
            if size > total / 3 * (col + 1) and col < 2:
                col += 1
            columns[col].append((name, items))
            size += len(items) + 2
        for c, column in enumerate(columns):
            holder = ctk.CTkFrame(self.body, fg_color="transparent")
            holder.grid(row=0, column=c, sticky="new", padx=6)
            holder.grid_columnconfigure(0, weight=1)
            for r, (name, items) in enumerate(column):
                self._section(holder, r, name, items)
        if self.week.plan.kosher:
            label(self.body, "Please note: " + KOSHER_DISCLAIMER + " Look for a reliable kosher certification on "
                  "packaged products.", 12, color=t.ORANGE_DARK, wrap=1000).grid(
                row=1, column=0, columnspan=3, sticky="w", padx=8, pady=(8, 0))

    def _switched(self, value):
        self.which = self.switch_names[value]
        self.refresh()

    def _plan(self):
        self.app.screens["week"].start_new = True
        self.app.show("week")

    def _section(self, parent, row, name, items):
        card = Card(parent)
        card.grid(row=row, column=0, sticky="we", pady=6)
        card.grid_columnconfigure(0, weight=1)
        basics = name.startswith("Basics")
        label(card, name, 14, "bold", t.MUTED if basics else t.TEXT).grid(row=0, column=0, sticky="w", padx=16, pady=(12, 4))
        for i, item in enumerate(items, start=1):
            n = len(item["recipes"])
            s = item["servings"]
            meta = "check you have" if basics else f"{n} recipe{'s' if n > 1 else ''} · {s} serving{'s' if s != 1 else ''}"
            var = ctk.BooleanVar(value=item["name"] in self.week.ticked)
            line = ctk.CTkFrame(card, fg_color="transparent")
            line.grid(row=i, column=0, sticky="we", padx=12, pady=1)
            line.grid_columnconfigure(1, weight=1)
            box = ctk.CTkCheckBox(line, text=item["name"], variable=var, font=t.font(13), text_color=t.TEXT,
                                  fg_color=t.ACCENT, hover_color=t.ACCENT_HOVER, border_color=t.FIELD_BORDER,
                                  checkbox_width=20, checkbox_height=20, corner_radius=5,
                                  command=lambda n=item["name"], v=var: self._tick(n, v))
            box.grid(row=0, column=0, sticky="w")
            if len(item["name"]) > 24:      # long names: details go on a second line
                label(line, meta, 11, color=t.MUTED).grid(row=1, column=0, columnspan=2, sticky="w", padx=(30, 0))
            else:
                label(line, meta, 11, color=t.MUTED, anchor="e").grid(row=0, column=1, sticky="e", padx=(6, 4))
            self.boxes[item["name"]] = (box, var)
            self._style(item["name"])
        ctk.CTkFrame(card, fg_color="transparent", height=8).grid(row=len(items) + 1, column=0)

    def _style(self, name):
        box, var = self.boxes[name]
        box.configure(text_color=t.MUTED if var.get() else t.TEXT,
                      font=ctk.CTkFont(family=t.FAMILY, size=13, overstrike=var.get()))

    def _tick(self, name, var):
        if var.get():
            self.week.ticked.add(name)
        else:
            self.week.ticked.discard(name)
        self.data.save_week(self.week)
        self._style(name)
        self._subtitle()

    def _subtitle(self):
        n = len(self.shopping.items)
        ticked = len(self.week.ticked & {i["name"] for i in self.shopping.items})
        start = self.week.start.strftime("%d %B").lstrip("0")
        people = f" · for {self.week.plan.people} people" if self.week.plan.people > 1 else ""
        self.subtitle.configure(text=f"Week of {start} · {n} items · {ticked} ticked off{people} · quantities aren't "
                                     "in the recipe data, so check each recipe")

    # ---------- printing and saving ----------
    def _text(self):
        text = self.shopping.to_text()
        for name in self.week.ticked:
            text = text.replace(f"[ ] {name} ", f"[x] {name} ")
        return text

    def save_file(self):
        path = filedialog.asksaveasfilename(parent=self, title="Save shopping list", defaultextension=".txt",
                                            initialfile="shopping_list.txt", filetypes=[("Text file", "*.txt")])
        if path:
            with open(path, "w", encoding="utf-8") as f:
                f.write(self._text() + "\n")
            self.app.toast.show(f"Saved to {os.path.basename(path)}")

    def print_list(self):
        path = os.path.join(tempfile.gettempdir(), "meal_planner_shopping_list.txt")
        with open(path, "w", encoding="utf-8") as f:
            f.write(self._text() + "\n")
        try:
            if sys.platform.startswith("win"):
                os.startfile(path, "print")            # sends it to the default printer
                self.app.toast.show("Sent to your printer")
            else:
                import subprocess
                subprocess.run(["lp", path], check=True)
                self.app.toast.show("Sent to your printer")
        except Exception:
            self.app.toast.show(f"Couldn't print - the list is saved at {path}", 5000)
