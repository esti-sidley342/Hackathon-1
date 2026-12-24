"""The main window: sidebar on the left, the current screen on the right."""

import sys

import customtkinter as ctk

from gui import theme as t
from gui.data import AppData
from gui.widgets import Toast, fmt, label

NAV = [
    ("home", "Home"),
    ("profile", "My profile & target"),
    ("preferences", "Food preferences"),
    ("find", "Find meals"),
    ("week", "Weekly plan"),
    ("shopping", "Shopping list"),
    ("rate", "Rate meals"),
    ("charts", "My charts"),
    ("insights", "Food insights"),
]


class Sidebar(ctk.CTkFrame):
    def __init__(self, app):
        super().__init__(app, fg_color=t.SIDEBAR, corner_radius=0, width=236)
        self.app = app
        self.grid_propagate(False)
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(len(NAV) + 1, weight=1)

        logo = ctk.CTkFrame(self, fg_color="transparent")
        logo.grid(row=0, column=0, sticky="w", padx=22, pady=(26, 22))
        bowl = ctk.CTkCanvas(logo, width=26, height=26, bg=t.SIDEBAR, highlightthickness=0)
        bowl.create_arc(2, -6, 24, 20, start=180, extent=180, style="arc", outline="#FFFFFF", width=2)
        bowl.create_line(2, 7, 24, 7, fill="#FFFFFF", width=2)
        for x in (9, 13, 17):
            bowl.create_line(x, 1, x, 4, fill="#FFFFFF", width=2)
        bowl.pack(side="left", padx=(0, 10))
        label(logo, "Meal Planner", 18, "bold", "#FFFFFF").pack(side="left")

        self.buttons = {}
        for i, (key, text) in enumerate(NAV, start=1):
            b = ctk.CTkButton(self, text=text, anchor="w", height=38, corner_radius=8, font=t.font(14),
                              fg_color="transparent", hover_color=t.SIDEBAR_HOVER, text_color=t.SIDEBAR_TEXT,
                              command=lambda k=key: app.show(k))
            b.grid(row=i, column=0, sticky="we", padx=14, pady=2)
            self.buttons[key] = b

        self.limit_box = ctk.CTkFrame(self, fg_color="#2A4A3B", corner_radius=12)
        self.limit_box.grid(row=len(NAV) + 2, column=0, sticky="we", padx=14, pady=(0, 24))
        label(self.limit_box, "Your daily limit", 12, color="#B8CBBF").pack(anchor="w", padx=14, pady=(12, 0))
        self.limit = label(self.limit_box, "", 19, "bold", "#FFFFFF")
        self.limit.pack(anchor="w", padx=14)
        self.limit_note = label(self.limit_box, "", 12, color="#B8CBBF", wrap=180)
        self.limit_note.pack(anchor="w", padx=14, pady=(0, 12))

    def select(self, key):
        for k, b in self.buttons.items():
            on = k == key
            b.configure(fg_color=t.ACCENT if on else "transparent", text_color="#FFFFFF" if on else t.SIDEBAR_TEXT,
                        font=t.font(14, "bold" if on else "normal"),
                        hover_color=t.ACCENT_HOVER if on else t.SIDEBAR_HOVER)

    def update_limit(self):
        profile = self.app.data.profile
        if "daily_limit" in profile:
            self.limit.configure(text=f"{fmt(profile['daily_limit'])} kcal")
            change = (profile["daily_limit"] - profile.get("maintenance", profile["daily_limit"])) * 7 / 7700
            if abs(change) < 0.05:
                note = "Keeping your weight"
            else:
                note = f"{'Losing' if change < 0 else 'Gaining'} ~{abs(change):.2f} kg a week"
            self.limit_note.configure(text=note)
        else:
            self.limit.configure(text="Not set yet")
            self.limit_note.configure(text="Work it out in My profile")
        count = self.app.data.unrated_count()
        self.buttons["rate"].configure(text="Rate meals" + (f"   ({count})" if count else ""))


class MealPlannerApp(ctk.CTk):
    def __init__(self, data=None):
        super().__init__(fg_color=t.BG)
        ctk.set_appearance_mode("light")
        t.pick_family(self)
        self.title("Meal Planner")
        self._fit_to_screen()
        self.data = data or AppData()
        self.toast = Toast(self)

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.sidebar = Sidebar(self)
        self.sidebar.grid(row=0, column=0, sticky="ns")
        self.content = ctk.CTkFrame(self, fg_color=t.BG, corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew")
        self.content.grid_columnconfigure(0, weight=1)
        self.content.grid_rowconfigure(0, weight=1)

        from gui.screens import SCREENS      # imported here: screens import the app's widgets
        self.screens = {key: cls(self.content, self) for key, cls in SCREENS.items()}
        self.current = None
        self.current_key = None
        self.data.load_in_background()
        self.protocol("WM_DELETE_WINDOW", self._close)
        self.show("home")

    def _fit_to_screen(self):
        """Open at 1320 x 840, or smaller to fit the screen (sizes are before Windows display scaling).
        On Windows the window starts maximised."""
        scale = self._get_window_scaling()
        width = min(1320, int(self.winfo_screenwidth() / scale) - 40)
        height = min(840, int(self.winfo_screenheight() / scale) - 100)
        self.geometry(f"{width}x{height}+10+10")
        self.minsize(min(1100, width), min(680, height))
        if sys.platform.startswith("win"):
            self.after(0, lambda: self.state("zoomed"))

    def _may_leave(self):
        """Ask what to do with unsaved changes on the current screen. False means stay."""
        screen = self.current
        if screen is None or not screen.has_unsaved_changes():
            return True
        from gui.widgets import ask_save
        answer = ask_save(self, screen.title)
        if answer == "save":
            screen.save_changes()
        return answer != "stay"

    def _close(self):
        if self._may_leave():
            self.destroy()

    def show(self, key):
        screen = self.screens[key]
        if self.current is not None and self.current is not screen and not self._may_leave():
            self.sidebar.select(self.current_key)
            return
        if self.current is not None and self.current is not screen:
            self.current.grid_forget()
        self.current, self.current_key = screen, key
        screen.grid(row=0, column=0, sticky="nsew")
        self.sidebar.select(key)
        self.sidebar.update_limit()
        screen.show()

    def refresh_sidebar(self):
        self.sidebar.update_limit()
