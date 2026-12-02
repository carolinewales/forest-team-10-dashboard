"""Clickable mockup of the three screens in design.md. Run: streamlit run mockup.py

Every number here is made up (seeded, so it is the same on every run). The
mockup never connects to the database. Team names are real; values are not.
Delete this file in Polish and deploy, once the real screens exist.
"""

import numpy as np
import pandas as pd
import streamlit as st

from dashboard import charts

st.set_page_config(page_title="Gridline dashboard (mockup)", layout="wide")
rng = np.random.default_rng(2025)

TEAMS = ["McLaren", "Mercedes", "Red Bull", "Ferrari", "Williams",
         "Racing Bulls", "Aston Martin", "Haas", "Kick Sauber", "Alpine"]

# ---- made-up data ---------------------------------------------------------
ALL = np.arange(1958, 2026)
season_rates = pd.DataFrame({
    "Season": ALL,
    "Pole-win share": np.clip(0.42 + 0.002 * (ALL - 1958) + rng.normal(0, 0.08, ALL.size), 0.2, 0.8),
    "Points rate, 11th or lower": np.clip(0.08 + 0.0025 * (ALL - 1958) + rng.normal(0, 0.03, ALL.size), 0, 0.4),
    "Podium rate, 11th or lower": np.clip(0.025 - 0.0003 * (ALL - 1958) + rng.normal(0, 0.006, ALL.size), 0, 0.05),
    "Top-3 points share": np.clip(0.75 - 0.001 * (ALL - 1958) + rng.normal(0, 0.06, ALL.size), 0.55, 0.9),
    "Top-3 wins share": np.clip(0.9 + rng.normal(0, 0.08, ALL.size), 0.6, 1.0),
    "Mechanical retirement rate": np.clip(0.35 - 0.0055 * (ALL - 1958) + rng.normal(0, 0.02, ALL.size), 0.02, 0.5),
    "Top-10 starters' mechanical rate": np.clip(0.3 - 0.005 * (ALL - 1958) + rng.normal(0, 0.02, ALL.size), 0.01, 0.5),
})

# Probability that a car starting in slot s finishes in slot f (rows sum to 1).
slots = np.arange(1, 21)
weights = np.exp(-((slots[None, :] - 0.9 * slots[:, None]) ** 2) / (2 * (1 + 0.25 * slots[:, None]) ** 2))
probs = weights / weights.sum(axis=1, keepdims=True)
grid_cells = pd.DataFrame(
    [(s, f, probs[s - 1, f - 1]) for s in slots for f in slots],
    columns=["Start slot", "Finish slot", "Probability"],
)
slot_table = pd.DataFrame({
    "Grid slot": slots,
    "Starters": rng.integers(380, 470, 20),
    "Average finish": (probs * slots).sum(axis=1).round(2),
    "Win rate": probs[:, 0],
    "Podium rate": probs[:, :3].sum(axis=1),
})

PIT = np.arange(1994, 2026)
pit_teams = pd.DataFrame(
    [(season, team, 24.5 - 0.02 * (season - 1994) + 0.08 * i + rng.normal(0, 0.25), i + 1)
     for season in PIT for i, team in enumerate(TEAMS)],
    columns=["Season", "Team", "Median stop (s)", "Championship position"],
)

standings = pd.DataFrame(
    [(season, team, pts) for season in ALL
     for team, pts in zip(TEAMS, sorted(rng.integers(5, 850, len(TEAMS)), reverse=True))],
    columns=["Season", "Team", "Points"],
)
standings["Position"] = standings.groupby("Season")["Points"].rank(ascending=False, method="first").astype(int)

runs = pd.DataFrame({
    "Team": ["Ferrari", "Red Bull", "Mercedes", "McLaren", "Williams", "Renault"],
    "First season": [1994, 2016, 2010, 2023, 1991, 2005],
    "Last season": [2008, 2025, 2024, 2025, 1997, 2006],
})
runs["Length"] = runs["Last season"] - runs["First season"] + 1
runs["Ongoing"] = runs["Last season"] == 2025


def in_range(df, lo, hi):
    return df[df["Season"].between(lo, hi)]


def season_tile(label, df, col, kind="percent"):
    """Latest season in range against the range average."""
    latest, avg = df[col].iloc[-1], df[col].mean()
    return {"label": label, "value": latest, "kind": kind, "delta": latest - avg, "versus": "vs range average"}


# ---- screens --------------------------------------------------------------
def saturday():
    st.warning("Mockup: made-up numbers")
    lo, hi = st.sidebar.slider("Seasons", 1958, 2025, (2000, 2025))
    df = in_range(season_rates, lo, hi)
    pole = df["Pole-win share"].iloc[-1]
    st.title("Saturday")
    st.write(f"Pole won {charts.fmt(pole, 'percent')} of races in {hi}; a car starting 11th "
             "or lower almost never reaches the podium.")
    charts.kpi_row([
        season_tile("Races won from pole", df, "Pole-win share"),
        season_tile("Points rate, 11th or lower", df, "Points rate, 11th or lower"),
        season_tile("Podium rate, 11th or lower", df, "Podium rate, 11th or lower"),
    ])

    charts.headline(f"Pole won {charts.fmt(pole, 'percent')} of races in {hi}",
                    f"Share of races won from grid slot 1, by season, {lo}–{hi}.")
    charts.show(charts.trend_line(df, "Season", "Pole-win share", kind="percent"))

    charts.headline(f"Grid slot 1 wins {charts.fmt(slot_table['Win rate'].iloc[0], 'percent')}; "
                    "slot 20 almost never wins",
                    f"Chance of each finishing slot by starting slot, {lo}–{hi}. Pit-lane starts left out.")
    charts.show(charts.heat_grid(grid_cells, "Start slot", "Finish slot", "Probability"))
    st.dataframe(slot_table, hide_index=True, column_config={
        "Win rate": st.column_config.NumberColumn(format="percent"),
        "Podium rate": st.column_config.NumberColumn(format="percent"),
    })

    pts = df["Points rate, 11th or lower"].iloc[-1]
    charts.headline(f"{charts.fmt(pts, 'percent')} of cars starting 11th or lower scored points in {hi}",
                    f"Share of starters from slot 11 or lower who finished in the points, {lo}–{hi}.")
    charts.show(charts.trend_line(df, "Season", "Points rate, 11th or lower", kind="percent"))


def race_day():
    st.warning("Mockup: made-up numbers")
    lo, hi = st.sidebar.slider("Seasons", 1994, 2025, (2000, 2025))
    df = in_range(season_rates, lo, hi)
    mech = df["Mechanical retirement rate"]
    st.title("Race day")
    st.write(f"Mechanical retirements fell from {charts.fmt(mech.iloc[0], 'percent')} ({lo}) to "
             f"{charts.fmt(mech.iloc[-1], 'percent')} ({hi}); faster pit stops gain only a fraction of a place.")
    faster, slower = 0.67, 0.54
    charts.kpi_row([
        {"label": "Mechanical retirements", "value": mech.iloc[-1], "kind": "percent",
         "delta": mech.iloc[-1] - mech.iloc[0], "versus": f"vs {lo}"},
        season_tile("Top-10 starters' mechanical rate", df, "Top-10 starters' mechanical rate"),
        {"label": "Places gained, faster stoppers", "value": faster, "kind": "number",
         "delta": faster - slower, "versus": "vs slower stoppers"},
    ])

    st.header("Reliability")
    left, right = st.columns(2)
    with left:
        charts.headline(f"Mechanical retirements fell to {charts.fmt(mech.iloc[-1], 'percent')}",
                        f"Share of starters retiring with a mechanical failure, {lo}–{hi}.")
        charts.show(charts.trend_line(df, "Season", "Mechanical retirement rate", kind="percent"))
    with right:
        top10 = df["Top-10 starters' mechanical rate"].iloc[-1]
        charts.headline(f"Top-10 starters at {charts.fmt(top10, 'percent')}",
                        f"Same rate for cars starting 1st–10th, {lo}–{hi}.")
        charts.show(charts.trend_line(df, "Season", "Top-10 starters' mechanical rate", kind="percent"))

    st.header("Pit crew")
    pit = in_range(pit_teams, lo, hi)
    champ = pit[(pit["Season"] == hi) & (pit["Championship position"] == 1)].iloc[0]
    charts.headline(f"{champ['Team']} had a {charts.fmt(champ['Median stop (s)'], 'seconds')} "
                    f"median stop and won the {hi} title",
                    f"Each dot is one team in one season, {lo}–{hi}. Pit-lane time; stops over twice "
                    "the race median left out.")
    charts.show(charts.scatter(pit, "Median stop (s)", "Championship position", "Team",
                               x_kind="number", highlight=champ["Team"], reverse_y=True))

    charts.headline(f"Faster stoppers gained {charts.fmt(faster, 'number')} places, slower "
                    f"{charts.fmt(slower, 'number')}",
                    f"Average places gained from grid to finish, by stop speed against the race median, {lo}–{hi}.")
    gains = pd.DataFrame({"Group": ["Faster than race median", "Slower than race median"],
                          "Places gained": [faster, slower]})
    charts.show(charts.ranked_bar(gains, "Group", "Places gained", kind="number"))


def market():
    st.warning("Mockup: made-up numbers")
    lo, hi = st.sidebar.slider("Seasons", 1958, 2025, (2000, 2025))
    pick = st.sidebar.selectbox("Chasing-pack season", list(range(2025, 1957, -1)))
    df = in_range(season_rates, lo, hi)
    pts_share, win_share = df["Top-3 points share"].iloc[-1], df["Top-3 wins share"].iloc[-1]
    shown = runs[(runs["Last season"] >= lo) & (runs["First season"] <= hi)]
    pack = standings[(standings["Season"] == pick) & (standings["Position"] >= 4)].copy()
    third = standings[(standings["Season"] == pick) & (standings["Position"] == 3)]["Points"].iloc[0]
    pack["Gap to 3rd"] = third - pack["Points"]
    leader = pack.sort_values("Position").iloc[0]

    st.title("Market")
    st.write(f"The top 3 took {charts.fmt(pts_share, 'percent')} of points in {hi}; "
             f"{leader['Team']} leads a chasing pack of {len(pack)} in {pick}.")
    charts.kpi_row([
        season_tile("Top-3 share of points", df, "Top-3 points share"),
        season_tile("Top-3 share of wins", df, "Top-3 wins share"),
        {"label": "Median top-3 run (seasons)", "value": shown["Length"].median(), "kind": "count"},
        {"label": "Longest top-3 run (seasons)", "value": shown["Length"].max(), "kind": "count"},
    ])

    charts.headline(f"The top 3 took {charts.fmt(pts_share, 'percent')} of points in {hi}",
                    f"Top 3 = positions 1–3 in the official constructors' standings, {lo}–{hi}.")
    left, right = st.columns(2)
    with left:
        st.caption("Share of points")
        charts.show(charts.trend_line(df, "Season", "Top-3 points share", kind="percent"))
    with right:
        st.caption("Share of race wins")
        charts.show(charts.trend_line(df, "Season", "Top-3 wins share", kind="percent"))

    charts.headline(f"{leader['Team']} led the chasing pack, {leader['Gap to 3rd']:,} points behind 3rd",
                    f"Teams 4th or lower in the {pick} constructors' standings, official points.")
    charts.show(charts.ranked_bar(pack, "Team", "Points", kind="count"))
    st.dataframe(pack[["Team", "Position", "Points", "Gap to 3rd"]].sort_values("Position"), hide_index=True)

    longest = shown.sort_values("Length", ascending=False).iloc[0]
    charts.headline(f"{longest['Team']}'s {longest['Length']}-season run is the longest",
                    f"Runs of consecutive seasons in the top 3 that overlap {lo}–{hi}; "
                    "seasons outside the range still count toward length.")
    st.dataframe(shown.sort_values("Length", ascending=False), hide_index=True)


st.navigation([
    st.Page(saturday, title="Saturday", default=True),
    st.Page(race_day, title="Race day", url_path="race-day"),
    st.Page(market, title="Market"),
]).run()
