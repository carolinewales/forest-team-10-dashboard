"""Issue #14, questions 4c and 4d: top-3 runs and run lengths (AC-17, AC-18).

A run is an unbroken stretch of consecutive seasons a team finished in the top 3
of the constructors' championship. Runs are worked out over the full history and
shown if they overlap the chosen seasons; a run still going in 2025, the last
season of the spec's history, is "ongoing" (spec.md, "Top-3 run" and "Run length summary").
"""

import statistics

import pytest
from dashboard.metrics import read_sql, top3_run_summary, top3_runs

RAW = """SELECT year, constructor_id, position_number
         FROM season_constructor_standing WHERE year <= 2025 ORDER BY constructor_id, year"""


def independent_runs(engine, first, last):
    """Raw standings in; the runs worked out by walking the seasons in Python, not SQL."""
    raw = read_sql(engine, RAW)
    top3 = raw[raw["position_number"] <= 3]
    runs = []
    for team, years in top3.groupby("constructor_id")["year"]:
        years = sorted(int(y) for y in years)
        start = prev = years[0]
        for y in years[1:] + [None]:
            if y is not None and y == prev + 1:
                prev = y
                continue
            runs.append((team, start, prev, prev - start + 1, prev == 2025))
            if y is not None:
                start = prev = y
    return {r for r in runs if r[1] <= last and r[2] >= first}


def shown_runs(df):
    return {(r.constructor_id, int(r.first_season), int(r.last_season), int(r.length), bool(r.ongoing))
            for r in df.itertuples()}


def test_ac17_runs_reconcile(engine):
    for first, last in ((1958, 2025), (2000, 2025), (1980, 1990)):
        assert shown_runs(top3_runs(engine, first, last)) == independent_runs(engine, first, last)


def test_ac17_ferrari_and_red_bull_runs(engine):
    df = top3_runs(engine, 2000, 2025)
    ferrari = df[(df["team"] == "Ferrari") & (df["first_season"] == 1994)]
    assert len(ferrari) == 1
    f = ferrari.iloc[0]
    assert (int(f["last_season"]), int(f["length"]), bool(f["ongoing"])) == (2008, 15, False)

    red_bull = df[(df["team"] == "Red Bull") & (df["first_season"] == 2016)]
    assert len(red_bull) == 1
    r = red_bull.iloc[0]
    assert (int(r["last_season"]), int(r["length"]), bool(r["ongoing"])) == (2025, 10, True)


def test_ac18_run_summary_reconciles(engine):
    for first, last in ((1958, 2025), (2000, 2025), (1980, 1990)):
        lengths = [r[3] for r in independent_runs(engine, first, last)]
        s = top3_run_summary(engine, first, last).iloc[0]
        assert int(s["runs"]) == len(lengths)
        assert float(s["median_length"]) == pytest.approx(statistics.median(lengths))
        assert int(s["longest"]) == max(lengths)


def test_ac18_run_summary_values(engine):
    s = top3_run_summary(engine, 2000, 2025)
    assert len(s) == 1
    row = s.iloc[0]
    assert (int(row["runs"]), float(row["median_length"]), int(row["longest"])) == (19, 4, 15)
