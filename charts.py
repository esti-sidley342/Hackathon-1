"""
Charts with seaborn and matplotlib.

- weight_chart(): weekly weight over time, with the trend the user's calorie
  target should give and their healthy-weight range (BMI 18.5-24.9)
- popular_foods_chart(): the main ingredients, recipes and ingredients the
  user has eaten most, from their food history

Each function saves a PNG and, if show=True, opens it in a window.
"""

import os
from datetime import timedelta

import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator
import pandas as pd
import seaborn as sns

from calorie_calculator import KCAL_PER_KG
from units import KG_PER_LB, format_weight

# Colours (validated categorical palette, light mode) and text inks
BLUE, ORANGE = "#257de0", "#f47230"
TEXT, TEXT_2, GRID, BAND = "#191919", "#666666", "#e6e6e6", "#9c9c9c"
HEALTHY_BMI = (18.5, 24.9)


def _style():
    sns.set_theme(style="whitegrid", rc={
        "axes.edgecolor": GRID, "grid.color": GRID, "axes.labelcolor": TEXT_2,
        "xtick.color": TEXT_2, "ytick.color": TEXT_2, "text.color": TEXT,
        "axes.titlecolor": TEXT, "font.size": 10, "axes.titlesize": 12,
    })


def _finish(fig, path, show):
    fig.tight_layout()
    if path:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    if show:
        plt.show()
    plt.close(fig)
    return path


def expected_weekly_change(profile):
    """kg per week the user's calorie target should give (negative = losing)."""
    if not profile or "daily_limit" not in profile or "maintenance" not in profile:
        return None
    return (profile["daily_limit"] - profile["maintenance"]) * 7 / KCAL_PER_KG


def weight_chart(entries, profile=None, path=None, show=True, unit="kg"):
    """entries: [{"date": "2026-12-22", "weight_kg": 68.4}, ...]
    unit: "kg", or "st" to draw in pounds (stone and pounds on the latest weight)."""
    if not entries:
        raise ValueError("No weights logged yet.")
    _style()
    factor, u = (1 / KG_PER_LB, "lb") if unit == "st" else (1, "kg")
    df = pd.DataFrame(entries)
    df["date"] = pd.to_datetime(df["date"])
    df["weight"] = df["weight_kg"] * factor
    first, last = df.iloc[0], df.iloc[-1]

    fig, ax = plt.subplots(figsize=(9, 5))
    sns.lineplot(data=df, x="date", y="weight", ax=ax, color=BLUE, linewidth=2,
                 marker="o", markersize=8, markeredgecolor="white", markeredgewidth=2,
                 label="Your weight")

    lows, highs = [df["weight"].min()], [df["weight"].max()]

    # Where the calorie target should take you
    per_week = expected_weekly_change(profile)
    if per_week is not None:
        end = max(last["date"], first["date"] + timedelta(weeks=4))
        days = pd.date_range(first["date"], end, freq="D")
        expected = first["weight"] + per_week * factor * (days - first["date"]).days / 7
        ax.plot(days, expected, color=ORANGE, linewidth=2, linestyle="--",
                label=f"Expected with your target ({per_week * factor:+.2f} {u}/week)")
        lows.append(expected.min())
        highs.append(expected.max())

    pad = max(1.5 * factor, (max(highs) - min(lows)) * 0.15)
    y_min, y_max = min(lows) - pad, max(highs) + pad
    ax.set_ylim(y_min, y_max)

    # Healthy weight range for the user's height: shaded if it's in view,
    # otherwise stated under the title
    note = ""
    if profile and profile.get("height_cm"):
        h = profile["height_cm"] / 100
        low, high = HEALTHY_BMI[0] * h * h * factor, HEALTHY_BMI[1] * h * h * factor
        text = f"Healthy range for your height: {low:.0f}-{high:.0f} {u} (BMI 18.5-24.9)"
        if low < y_max and high > y_min:
            ax.axhspan(low, high, color=BAND, alpha=0.15, linewidth=0, label=text)
        else:
            where = "below" if high <= y_min else "above"
            note = f"{text} - {where} this chart"

    # Direct label on the latest weight
    change = last["weight"] - first["weight"]
    label = format_weight(last["weight_kg"], unit) if unit == "st" else f"{last['weight_kg']:.1f} kg"
    if len(df) > 1:
        label += f"  ({change:+.1f} {u})"
    ax.annotate(label, (last["date"], last["weight"]), xytext=(10, 10),
                textcoords="offset points", color=TEXT, fontsize=10, fontweight="bold")

    since = first["date"].strftime("%d %b %Y")
    if note:
        ax.text(0, 1.02, note, transform=ax.transAxes, color=TEXT_2, fontsize=9, va="bottom")
    ax.set_xlabel("")
    ax.set_ylabel(f"Weight ({u})")
    # Weekly ticks (on Mondays) for up to ~4 months, monthly after that
    span_weeks = max(1, (ax.get_xlim()[1] - ax.get_xlim()[0]) / 7)
    if span_weeks <= 18:
        ax.xaxis.set_major_locator(mdates.WeekdayLocator(byweekday=mdates.MO,
                                                         interval=max(1, round(span_weeks / 8))))
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%d %b"))
    else:
        ax.xaxis.set_major_locator(mdates.MonthLocator())
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.grid(axis="x", visible=False)
    sns.despine(ax=ax, left=True, bottom=True)
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    ax.set_title(f"Your weight since {since}", loc="left", fontweight="bold",
                 pad=22 if note else 12)
    return _finish(fig, path, show)


def _bar_panel(ax, items, title, max_label=32):
    if not items:
        ax.text(0.5, 0.5, "Nothing yet", ha="center", va="center", color=TEXT_2,
                transform=ax.transAxes)
        ax.set_axis_off()
        return
    labels = [name if len(name) <= max_label else name[:max_label - 1] + "…" for name, _ in items]
    counts = [count for _, count in items]
    sns.barplot(x=counts, y=labels, ax=ax, color=BLUE, saturation=1, width=0.6, orient="h")
    for i, count in enumerate(counts):
        ax.text(count, i, f"  {count}", va="center", color=TEXT, fontsize=9)
    ax.set_title(title, loc="left", fontweight="bold")
    ax.set_xlabel("Meals")
    ax.set_ylabel("")
    ax.set_xlim(0, max(counts) * 1.18)
    ax.xaxis.set_major_locator(MaxNLocator(integer=True))
    ax.grid(axis="y", visible=False)
    sns.despine(ax=ax, left=True, bottom=True)


def popular_foods_chart(history, path=None, show=True, n=10):
    """history: a FoodHistory."""
    if len(history) == 0:
        raise ValueError("Your food history is empty.")
    _style()
    entries = history.entries
    fig, axes = plt.subplots(1, 3, figsize=(17, 6))
    _bar_panel(axes[0], history.top_groups(n), "Main ingredients")
    _bar_panel(axes[1], history.top_ingredients(n), "Ingredients (not counting basics)")
    _bar_panel(axes[2], history.top_recipes(n), "Recipes")
    dates = sorted(e["date"] for e in entries)
    fig.suptitle(f"Your most eaten foods  -  {len(entries)} meals saved, "
                 f"{dates[0]} to {dates[-1]}", x=0.01, ha="left", fontweight="bold",
                 color=TEXT, fontsize=13)
    return _finish(fig, path, show)
