"""Issue #11, question 3b: places gained by drivers with faster vs slower stops than their race's median (AC-10, AC-11).

Stop speed: a driver's mean counted stop time in a race, below that race's median = faster, otherwise slower.
Places gained: grid_position_number - position_number, classified finishers with a grid slot (spec.md).
"""

from statistics import median

import pandas as pd

from dashboard.metrics import places_gained_by_stop_speed, read_sql

STOPS = """SELECT p.race_id, p.driver_id, p.time_millis
           FROM pit_stop p JOIN race r ON r.id = p.race_id WHERE r.year = :year"""
RESULTS = """SELECT rr.race_id, rr.driver_id, rr.grid_position_number - rr.position_number AS gained
             FROM race_result rr JOIN race r ON r.id = rr.race_id
             WHERE r.year = :year AND rr.position_number IS NOT NULL AND rr.grid_position_number > 0"""


def independent(engine, year):
    """Raw stops and results in; medians, groups and averages worked out in Python, not SQL."""
    stops = read_sql(engine, STOPS, {"year": year})
    race_med = stops.groupby("race_id")["time_millis"].agg(median)
    counted = stops[stops["time_millis"] <= 2 * stops["race_id"].map(race_med)]
    drivers = counted.groupby(["race_id", "driver_id"])["time_millis"].mean().rename("mean_stop").reset_index()
    faster = drivers["mean_stop"] < drivers["race_id"].map(race_med)
    drivers["group"] = faster.map({True: "faster", False: "slower"})
    joined = drivers.merge(read_sql(engine, RESULTS, {"year": year}), on=["race_id", "driver_id"])
    return joined.groupby("group")["gained"].agg(["count", "mean"])


def overall(df):
    return df[df["year"].isna()].set_index("group")


def test_ac11_places_gained_reconciles(engine):
    for year in (2012, 2018, 2025):
        df = places_gained_by_stop_speed(engine, year, year)
        expected = independent(engine, year)
        got = overall(df)
        season = df[df["year"] == year].set_index("group")
        for group, row in expected.iterrows():
            for frame in (got, season):
                assert frame.loc[group, "driver_races"] == row["count"]
                assert round(frame.loc[group, "places_gained"], 6) == round(row["mean"], 6)


def test_ac11_places_gained_2025(engine):
    got = overall(places_gained_by_stop_speed(engine, 2025, 2025))
    assert (round(got.loc["faster", "places_gained"], 2), got.loc["faster", "driver_races"]) == (0.67, 180)
    assert (round(got.loc["slower", "places_gained"], 2), got.loc["slower", "driver_races"]) == (0.54, 224)


def test_ac11_overall_spans_seasons(engine):
    df = places_gained_by_stop_speed(engine, 2023, 2025)
    seasons = df[df["year"].notna()]
    assert sorted(seasons["year"].unique()) == [2023, 2024, 2025]
    got = overall(df)
    for group in ("faster", "slower"):
        rows = seasons[seasons["group"] == group]
        assert got.loc[group, "driver_races"] == rows["driver_races"].sum()
        weighted = (rows["places_gained"] * rows["driver_races"]).sum() / rows["driver_races"].sum()
        assert round(got.loc[group, "places_gained"], 6) == round(weighted, 6)


def test_ac10_long_stops_excluded_from_3b(engine):
    # 2025's one over-long stop must not count: totals match the independent count of counted stops.
    expected = independent(engine, 2025)
    got = overall(places_gained_by_stop_speed(engine, 2025, 2025))
    assert got["driver_races"].sum() == expected["count"].sum() == 404
    assert not pd.isna(got["places_gained"]).any()
