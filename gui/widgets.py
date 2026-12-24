"""Small reusable widgets: cards, labels, buttons, stat tiles, chips and dialogs."""

import customtkinter as ctk

from gui import theme as t


def fmt(n):
    """1480 -> '1,480'."""
    return f"{round(n):,}"


def label(parent, text="", size=13, weight="normal", color=t.TEXT, wrap=0, **kw):
    kw.setdefault("anchor", "w")
    kw.setdefault("justify", "left")
    return ctk.CTkLabel(parent, text=text, font=t.font(size, weight), text_color=color,
                        wraplength=wrap, **kw)


class Card(ctk.CTkFrame):
    """White rounded panel with a thin border."""

    def __init__(self, parent, fg=t.CARD, border=t.BORDER, radius=14, **kw):
        super().__init__(parent, fg_color=fg, border_color=border, border_width=1 if border else 0,
                         corner_radius=radius, **kw)


def primary_button(parent, text, command=None, width=0, **kw):
    return ctk.CTkButton(parent, text=text, command=command, fg_color=t.ACCENT, hover_color=t.ACCENT_HOVER,
                         text_color="#FFFFFF", font=t.font(13, "bold"), corner_radius=10, height=38,
                         width=width or 120, **kw)


def secondary_button(parent, text, command=None, width=0, **kw):
    return ctk.CTkButton(parent, text=text, command=command, fg_color=t.CARD, hover_color=t.SUBTLE,
                         text_color=t.TEXT_2, border_color=t.FIELD_BORDER, border_width=1,
                         font=t.font(13, "bold"), corner_radius=10, height=38, width=width or 110, **kw)


def small_button(parent, text, command=None, width=56, **kw):
    return ctk.CTkButton(parent, text=text, command=command, fg_color=t.CARD, hover_color=t.SUBTLE,
                         text_color=t.TEXT_2, border_color=t.FIELD_BORDER, border_width=1,
                         font=t.font(12, "bold"), corner_radius=8, height=28, width=width, **kw)


def link_button(parent, text, command=None, **kw):
    return ctk.CTkButton(parent, text=text, command=command, fg_color="transparent",
                         hover_color=t.ACCENT_SOFT, text_color=t.ACCENT_DARK, font=t.font(13, "bold"),
                         height=28, width=10, corner_radius=8, **kw)


class Segmented(ctk.CTkSegmentedButton):
    """A segmented button whose selected option has white text (like the mockups)."""

    def _select_button_by_value(self, value):
        super()._select_button_by_value(value)
        if value in self._buttons_dict:
            self._buttons_dict[value].configure(text_color="#FFFFFF")

    def _unselect_button_by_value(self, value):
        super()._unselect_button_by_value(value)
        if value in self._buttons_dict:
            self._buttons_dict[value].configure(text_color=t.TEXT_2)


def segmented(parent, values, command=None, value=None, **kw):
    seg = Segmented(parent, values=values, command=command, font=t.font(13, "bold"),
                                 fg_color=t.SUBTLE, selected_color=t.ACCENT, selected_hover_color=t.ACCENT_HOVER,
                                 unselected_color=t.SUBTLE, unselected_hover_color="#E6EBE6",
                                 text_color=t.TEXT_2, corner_radius=10, height=36, **kw)
    seg.set(value if value is not None else values[0])
    return seg


def small_segmented(parent, values, command=None, value=None):
    """A compact switch, e.g. between cm and ft in."""
    seg = Segmented(parent, values=values, command=command, font=t.font(11, "bold"), fg_color=t.SUBTLE,
                    selected_color=t.ACCENT, selected_hover_color=t.ACCENT_HOVER, unselected_color=t.SUBTLE,
                    unselected_hover_color="#E6EBE6", text_color=t.TEXT_2, corner_radius=8, height=24)
    seg.set(value if value is not None else values[0])
    return seg


def entry(parent, value="", width=100, **kw):
    e = ctk.CTkEntry(parent, width=width, height=38, font=t.font(13), fg_color=t.CARD,
                     border_color=t.FIELD_BORDER, text_color=t.TEXT, corner_radius=8, **kw)
    if value != "":
        e.insert(0, str(value))
    return e


def option_menu(parent, values, value=None, command=None, width=200, **kw):
    menu = ctk.CTkOptionMenu(parent, values=values, command=command, width=width, height=38,
                             font=t.font(13), dropdown_font=t.font(13), fg_color=t.CARD,
                             button_color=t.CARD, button_hover_color=t.SUBTLE, text_color=t.TEXT,
                             dropdown_fg_color=t.CARD, dropdown_text_color=t.TEXT,
                             dropdown_hover_color=t.ACCENT_SOFT, corner_radius=8, **kw)
    menu.set(value if value is not None else values[0])
    return menu


def field(parent, text):
    """A small grey heading above an input."""
    return label(parent, text, 13, "bold", t.TEXT_2)


class StatCard(Card):
    """A number tile: title, big value, small unit, optional note underneath."""

    def __init__(self, parent, title, value="–", unit="", note="", **kw):
        super().__init__(parent, **kw)
        self.grid_columnconfigure(0, weight=1)
        label(self, title, 13, color=t.MUTED).grid(row=0, column=0, sticky="w", padx=18, pady=(14, 0))
        row = ctk.CTkFrame(self, fg_color="transparent")
        row.grid(row=1, column=0, sticky="w", padx=18)
        self._value = label(row, value, 24, "bold")
        self._value.pack(side="left")
        self._unit = label(row, unit, 13, color=t.MUTED)
        self._unit.pack(side="left", padx=(6, 0), pady=(8, 0))
        self._note = label(self, note, 12, color=t.MUTED, wrap=260)
        self._note.grid(row=2, column=0, sticky="w", padx=18, pady=(0, 14))

    def set(self, value, unit=None, note=None):
        self._value.configure(text=value)
        if unit is not None:
            self._unit.configure(text=unit)
        if note is not None:
            self._note.configure(text=note)


class Chip(ctk.CTkFrame):
    """A rounded word with an × button, e.g. a favourite food."""

    def __init__(self, parent, text, on_remove, fg=t.ACCENT_SOFT, ink=t.ACCENT_DARK):
        super().__init__(parent, fg_color=fg, corner_radius=14)
        label(self, text, 12, "bold", ink).pack(side="left", padx=(10, 2), pady=3)
        ctk.CTkButton(self, text="×", width=20, height=20, fg_color="transparent", hover_color=t.CARD,
                      text_color=ink, font=t.font(13, "bold"), command=on_remove).pack(side="left", padx=(0, 6))


class Banner(ctk.CTkFrame):
    """A coloured strip with a bold lead and normal text, e.g. 'Your week: ...'."""

    def __init__(self, parent, lead="", text="", fg=t.ACCENT_SOFT, ink=t.ACCENT_DARK, wrap=900):
        super().__init__(parent, fg_color=fg, corner_radius=12)
        self.grid_columnconfigure(0, weight=1)
        self._label = label(self, "", 13, color=t.TEXT_2, wrap=wrap)
        self._label.grid(row=0, column=0, sticky="we", padx=16, pady=12)
        self._ink = ink
        self.set(lead, text)
        self.bind("<Configure>", self._rewrap)

    def _rewrap(self, event):
        """Wrap the text to the strip's width (minus any button on the right)."""
        scale = self._get_widget_scaling()        # Windows display scaling, e.g. 1.25
        extra = sum(w.winfo_width() for w in self.grid_slaves(row=0, column=1))
        width = round((event.width - extra) / scale) - 40
        if width > 100 and abs(width - self._label.cget("wraplength")) > 4:
            self._label.configure(wraplength=width)

    def set(self, lead, text):
        self._label.configure(text=(lead + " " if lead else "") + text)


class Toast:
    """A message that appears at the bottom of the window for a few seconds."""

    def __init__(self, root):
        self.root = root
        self._label = None
        self._job = None

    def show(self, text, ms=2600):
        if self._label is None:
            self._label = ctk.CTkLabel(self.root, text="", fg_color=t.TEXT, text_color="#FFFFFF",
                                       corner_radius=10, font=t.font(13, "bold"), padx=18, pady=10)
        self._label.configure(text=text)
        self._label.place(relx=0.58, rely=0.96, anchor="s")
        self._label.lift()
        if self._job:
            self.root.after_cancel(self._job)
        self._job = self.root.after(ms, self._label.place_forget)


class Dialog(ctk.CTkToplevel):
    """A modal window centred over the main window."""

    def __init__(self, parent, title, width=560, height=420):
        super().__init__(parent)
        self.title(title)
        self.configure(fg_color=t.CARD)
        self.resizable(False, False)
        root = parent.winfo_toplevel()
        root.update_idletasks()
        x = root.winfo_rootx() + (root.winfo_width() - width) // 2
        y = root.winfo_rooty() + max(20, (root.winfo_height() - height) // 2)
        self.geometry(f"{width}x{height}+{max(x, 0)}+{max(y, 0)}")
        self.transient(root)
        self.after(50, self._grab)

    def _grab(self):
        try:
            self.grab_set()
            self.focus_set()
        except Exception:          # window closed before it was shown
            pass


def ask_yes_no(parent, title, message, yes="Yes", no="No"):
    """A simple modal question. Returns True or False."""
    answer = {"value": False}
    dlg = Dialog(parent, title, 460, 210)
    dlg.grid_columnconfigure(0, weight=1)
    label(dlg, title, 17, "bold").grid(row=0, column=0, sticky="w", padx=24, pady=(22, 6))
    label(dlg, message, 13, color=t.TEXT_2, wrap=410).grid(row=1, column=0, sticky="w", padx=24)
    buttons = ctk.CTkFrame(dlg, fg_color="transparent")
    buttons.grid(row=2, column=0, sticky="e", padx=24, pady=22)

    def close(value):
        answer["value"] = value
        dlg.destroy()

    secondary_button(buttons, no, lambda: close(False)).pack(side="left", padx=(0, 10))
    primary_button(buttons, yes, lambda: close(True)).pack(side="left")
    dlg.wait_window()
    return answer["value"]


def ask_save(parent, screen_title):
    """Unsaved changes: returns "save", "discard" or "stay"."""
    answer = {"value": "stay"}
    dlg = Dialog(parent, "Unsaved changes", 520, 180)
    dlg.grid_columnconfigure(0, weight=1)
    label(dlg, "Save your changes?", 17, "bold").grid(row=0, column=0, sticky="w", padx=24, pady=(22, 6))
    label(dlg, f"You've changed your {screen_title.lower()} but haven't saved them yet.", 13,
          color=t.TEXT_2, wrap=470).grid(row=1, column=0, sticky="w", padx=24)
    buttons = ctk.CTkFrame(dlg, fg_color="transparent")
    buttons.grid(row=2, column=0, sticky="e", padx=24, pady=22)

    def close(value):
        answer["value"] = value
        dlg.destroy()

    secondary_button(buttons, "Stay", lambda: close("stay"), width=80).pack(side="left", padx=(0, 10))
    secondary_button(buttons, "Leave without saving", lambda: close("discard"), width=170).pack(side="left", padx=(0, 10))
    primary_button(buttons, "Save", lambda: close("save"), width=90).pack(side="left")
    dlg.protocol("WM_DELETE_WINDOW", lambda: close("stay"))
    dlg.wait_window()
    return answer["value"]


def show_info(parent, title, message):
    dlg = Dialog(parent, title, 480, 230)
    dlg.grid_columnconfigure(0, weight=1)
    label(dlg, title, 17, "bold").grid(row=0, column=0, sticky="w", padx=24, pady=(22, 6))
    label(dlg, message, 13, color=t.TEXT_2, wrap=430).grid(row=1, column=0, sticky="w", padx=24)
    primary_button(dlg, "OK", dlg.destroy).grid(row=2, column=0, sticky="e", padx=24, pady=22)
