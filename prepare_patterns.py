#!/usr/bin/env python3
"""
Learn patterns from real Food.com users (pandas + numpy).

Reads data/RAW_interactions.csv (1.1 million reviews: user, recipe, date, rating)
and data/recipes_clean.csv, and writes three files the recommender uses:

  data/recipe_stats.csv       - how popular each recipe is: number of reviews and
                                average star rating (0 = "no rating" is left out)
  data/recipe_next.csv        - sequential pattern 1: "people who made A made B next".
                                For each user, reviews are put in date order and each
                                recipe is paired with the next one they reviewed
                                (within 30 days). Pairs seen at least twice are kept,
                                up to 10 per recipe.
  data/group_transitions.csv  - sequential pattern 2: how likely each main-ingredient
                                group is to follow another (e.g. Chicken -> Pasta),
                                as "lift": P(next group | previous group) / P(next group).
                                Lift > 1 means the pair happens more than chance.

Run once, after prepare_dataset.py:  python prepare_patterns.py
"""

import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
INTERACTIONS = os.path.join(DATA, "RAW_interactions.csv")
RECIPES = os.path.join(DATA, "recipes_clean.csv")

MAX_GAP_DAYS = 30        # only count "next" recipes reviewed within this many days
MIN_PAIR_COUNT = 2       # a pair must happen at least this often to count
TOP_NEXT = 10            # keep this many "made next" recipes per recipe
MIN_GROUP_PAIRS = 200    # ignore group transitions with fewer examples


def load():
    for path in (INTERACTIONS, RECIPES):
        if not os.path.exists(path):
            sys.exit(f"Can't find {path}. Unzip RAW_interactions.csv into data/ and run "
                     "prepare_dataset.py first.")
    reviews = pd.read_csv(INTERACTIONS, usecols=["user_id", "recipe_id", "date", "rating"],
                          parse_dates=["date"])
    recipes = pd.read_csv(RECIPES, usecols=["id", "name", "main_ingredients"], keep_default_na=False)
    return reviews, recipes


def recipe_stats(reviews, recipes):
    rated = reviews[reviews["rating"] > 0]            # 0 means a review with no star rating
    stats = pd.DataFrame({
        "n_reviews": reviews.groupby("recipe_id").size(),
        "avg_rating": rated.groupby("recipe_id")["rating"].mean().round(2),
    })
    stats = stats.reindex(recipes["id"]).rename_axis("id").reset_index()
    stats["n_reviews"] = stats["n_reviews"].fillna(0).astype(int)
    return stats


def consecutive_pairs(reviews, recipe_ids):
    """Each user's reviews in date order, paired with the review that came next."""
    r = reviews[reviews["recipe_id"].isin(recipe_ids)].sort_values(["user_id", "date"])
    r["next_id"] = r.groupby("user_id")["recipe_id"].shift(-1)
    r["gap_days"] = (r.groupby("user_id")["date"].shift(-1) - r["date"]).dt.days
    pairs = r.dropna(subset=["next_id"])
    pairs = pairs[(pairs["gap_days"] <= MAX_GAP_DAYS) & (pairs["next_id"] != pairs["recipe_id"])]
    pairs = pairs.astype({"next_id": int})
    return pairs[["user_id", "recipe_id", "next_id", "gap_days"]]


def recipe_next(pairs, names):
    counts = pairs.groupby(["recipe_id", "next_id"]).size().rename("count").reset_index()
    counts = counts[counts["count"] >= MIN_PAIR_COUNT]
    counts = (counts.sort_values(["recipe_id", "count"], ascending=[True, False])
              .groupby("recipe_id").head(TOP_NEXT))
    counts["name"] = counts["recipe_id"].map(names)
    counts["next_name"] = counts["next_id"].map(names)
    return counts[["recipe_id", "name", "next_id", "next_name", "count"]]


def group_transitions(pairs, groups):
    """Lift of each 'group A then group B' transition."""
    g = pairs.assign(from_group=pairs["recipe_id"].map(groups),
                     to_group=pairs["next_id"].map(groups))
    g = g.explode("from_group").explode("to_group").dropna(subset=["from_group", "to_group"])
    counts = g.groupby(["from_group", "to_group"]).size().rename("count").reset_index()
    from_totals = counts.groupby("from_group")["count"].transform("sum")
    counts["prob"] = counts["count"] / from_totals                         # P(to | from)
    base = counts.groupby("to_group")["count"].sum() / counts["count"].sum()  # P(to)
    counts["lift"] = (counts["prob"] / counts["to_group"].map(base)).round(3)
    counts["prob"] = counts["prob"].round(4)
    return counts[counts["count"] >= MIN_GROUP_PAIRS].sort_values("lift", ascending=False)


def main():
    print("Reading reviews...")
    reviews, recipes = load()
    names = recipes.set_index("id")["name"]
    groups = recipes.set_index("id")["main_ingredients"].str.split(";").map(
        lambda gs: [g for g in gs if g])

    stats = recipe_stats(reviews, recipes)
    stats.to_csv(os.path.join(DATA, "recipe_stats.csv"), index=False)
    reviewed = stats[stats["n_reviews"] > 0]
    print(f"  {len(reviews):,} reviews; {len(reviewed):,} of {len(recipes):,} app recipes reviewed")
    print(f"  median reviews per recipe {reviewed['n_reviews'].median():.0f}, "
          f"mean rating {np.nanmean(stats['avg_rating']):.2f}")

    pairs = consecutive_pairs(reviews, set(recipes["id"]))
    print(f"\nSequential patterns: {len(pairs):,} 'made next within {MAX_GAP_DAYS} days' pairs "
          f"from {pairs['user_id'].nunique():,} users")

    nxt = recipe_next(pairs, names)
    nxt.to_csv(os.path.join(DATA, "recipe_next.csv"), index=False)
    print(f"  {len(nxt):,} repeated recipe pairs kept, for {nxt['recipe_id'].nunique():,} recipes")
    print("  Most common pairs:")
    for _, row in nxt.sort_values("count", ascending=False).head(5).iterrows():
        print(f"    {row['name'][:40]:<40} -> {row['next_name'][:40]}  ({row['count']}x)")

    trans = group_transitions(pairs, groups)
    trans.to_csv(os.path.join(DATA, "group_transitions.csv"), index=False)
    print(f"\n  {len(trans)} ingredient-group transitions. Strongest (lift):")
    for _, row in trans.head(5).iterrows():
        print(f"    {row['from_group']:<16} -> {row['to_group']:<16} lift {row['lift']:.2f}")
    print("\nSaved recipe_stats.csv, recipe_next.csv and group_transitions.csv in data/")


if __name__ == "__main__":
    main()
