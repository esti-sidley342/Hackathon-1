"""The Screen base class every page of the app inherits from."""

import customtkinter as ctk

from gui import theme as t
from gui.widgets import label, primary_button, secondary_button


class Screen(ctk.CTkFrame):
    """One page of the app.

    Subclasses set `title` and `needs_meals`, build their widgets in build(),
    and refresh what they show in refresh() - called every time the page is
    opened (polymorphism: the app calls show() the same way for every screen).
    """

    title = ""
    needs_meals = False       # True if the page can't work until the recipes have loaded

    def __init__(self, master, app):
        super().__init__(master, fg_color=t.BG, corner_radius=0)
        self.app = app
        self.data = app.data
        self.grid_columnconfigure(0, weight=1)
        self._built = False
        self._loading = None

    # ---------- called by the app ----------
    def show(self):
        if self.needs_meals and not self.data.ready:
            self._show_loading()
            return
        if self._loading is not None:
            self._loading.destroy()
            self._loading = None
        if not self._built:
            self.build()
            self._built = True
        self.refresh()

    def _show_loading(self):
        if self._loading is None:
            self._loading = ctk.CTkFrame(self, fg_color=t.BG)
            self._loading.place(relx=0, rely=0, relwidth=1, relheight=1)
            label(self._loading, "Loading recipes...", 20, "bold").place(relx=0.5, rely=0.42, anchor="center")
            label(self._loading, "The Food.com recipes take a few seconds to load the first time.",
                  13, color=t.MUTED).place(relx=0.5, rely=0.48, anchor="center")
        self.after(300, self._wait_for_meals)

    def _wait_for_meals(self):
        if self.data.ready and self.app.current is self:
            self.show()
        elif not self.data.ready:
            self.after(300, self._wait_for_meals)

    # ---------- for subclasses ----------
    def build(self):
        raise NotImplementedError

    def refresh(self):
        pass

    def has_unsaved_changes(self):
        """True if leaving now would lose something the user changed (overridden by screens with a Save button)."""
        return False

    def save_changes(self):
        pass

    def header(self, title, subtitle="", buttons=(), row=0):
        """Page title and subtitle on the left, buttons on the right.
        buttons: [(text, command, primary?)]. Returns the subtitle label."""
        bar = ctk.CTkFrame(self, fg_color="transparent")
        bar.grid(row=row, column=0, sticky="we", padx=36, pady=(28, 16))
        bar.grid_columnconfigure(0, weight=1)
        label(bar, title, 26, "bold").grid(row=0, column=0, sticky="w")
        sub = label(bar, subtitle, 13, color=t.MUTED)
        sub.grid(row=1, column=0, sticky="w", pady=(2, 0))
        box = ctk.CTkFrame(bar, fg_color="transparent", width=1, height=1)
        box.grid(row=0, column=1, rowspan=2, sticky="e")
        self.header_buttons = {}
        for text, command, primary in buttons:
            make = primary_button if primary else secondary_button
            button = make(box, text, command)
            button.pack(side="left", padx=(10, 0))
            self.header_buttons[text] = button
        return sub
