"""Colours and fonts shared by every screen (taken from the mockups)."""

import customtkinter as ctk

SIDEBAR = "#1F3A2E"
SIDEBAR_HOVER = "#2A4B3C"
SIDEBAR_TEXT = "#DCE7E0"
ACCENT = "#2F7D59"
ACCENT_HOVER = "#276B4B"
ACCENT_DARK = "#1F6B4A"
ACCENT_SOFT = "#E7F3EC"
ACCENT_BORDER = "#9FCDB4"
BG = "#F4F6F2"
CARD = "#FFFFFF"
BORDER = "#E3E8E4"
FIELD_BORDER = "#D5DBD6"
SUBTLE = "#F4F6F2"
LEFTOVER = "#F7F8F6"
CELL = "#EEF3EF"
TEXT = "#1C1F1D"
TEXT_2 = "#3E4641"
MUTED = "#5B635E"
ORANGE = "#B4561C"
ORANGE_DARK = "#8A3F12"
ORANGE_SOFT = "#FBEADF"
ORANGE_BORDER = "#EBB894"
NOTE_BG = "#FDF3E9"
NOTE_BORDER = "#F0C9A4"
STAR_COLOURS = ["#9B3B2E", "#B4561C", "#8A6D1F", "#2F7D59", "#1F5A40"]

FAMILY = "Segoe UI"          # replaced by pick_family() when the window opens

_fonts = {}


def pick_family(root):
    """Segoe UI on Windows; the closest available font elsewhere."""
    global FAMILY
    from tkinter import font as tkfont
    families = set(tkfont.families(root))
    for name in ("Segoe UI", "Inter", "Helvetica Neue", "Helvetica", "DejaVu Sans", "Arial"):
        if name in families:
            FAMILY = name
            break


def font(size=13, weight="normal"):
    """A cached CTkFont (create fonts only after the window exists)."""
    key = (size, weight)
    if key not in _fonts:
        _fonts[key] = ctk.CTkFont(family=FAMILY, size=size, weight=weight)
    return _fonts[key]
