"""Issue #10, question 3a: team median pit-stop time against championship position (AC-9, AC-10).

Counted stop: a pit_stop row at most twice its race's median stop time (spec.md).
"""

from statistics import median

import pandas as pd

from dashboard.metrics import read_sql, team_pit_stops
from tests.conftest import scalar

RAW = """SELECT p.race_id, p.constructor_id, p.time_millis
         FROM pit_stop p JOIN race r ON r.id = p.race_id WHERE r.year = :year"""


def independent(engine, year):
    """Raw stops in, race medians and team medians worked out in Python, not SQL."""
    raw = read_sql(engine, RAW, {"year": year})
    race_med = raw.groupby("race_id")["time_millis"].agg(median)
    counted = raw[raw["time_millis"] <= 2 * raw["race_id"].map(race_med)]
    return counted, counted.groupby("constructor_id")["time_millis"].agg(["count", median])


def test_ac9_team_median_stop_reconciles(engine):
    for year in (2005, 2015, 2025):
        df = team_pit_stops(engine, year, year).set_index("constructor_id")
        _, expected = independent(engine, year)
        assert set(df.index) == set(expected.index)
        for team, row in expected.iterrows():
            assert df.loc[team, "stops"] == row["count"]
            assert round(df.loc[team, "median_stop"], 3) == round(row["median"] / 1000, 3)
            pos = scalar(
                engine,
                "SELECT MIN(position_number) FROM season_constructor_standing WHERE year = :y AND constructor_id = :c",
                {"y": year, "c": team},
            )
            assert (pd.isna(df.loc[team, "position"]) and pos is None) or df.loc[team, "position"] == pos


def test_ac9_team_median_stop_2025(engine):
    df = team_pit_stops(engine, 2025, 2025).set_index("constructor_id")
    assert (df.loc["mclaren", "median_stop"], df.loc["mclaren", "stops"], df.loc["mclaren", "position"]) == (23.113, 81, 1)
    assert (df.loc["williams", "median_stop"], df.loc["williams", "stops"], df.loc["williams", "position"]) == (23.834, 78, 5)
    assert df.loc["mclaren", "team"] == "McLaren"


def test_ac10_long_stops_excluded(engine):
    # 2025 has 769 stops; exactly one is longer than twice its race's median.
    counted, _ = independent(engine, 2025)
    assert scalar(engine, "SELECT COUNT(*) FROM pit_stop p JOIN race r ON r.id = p.race_id WHERE r.year = 2025") == 769
    assert len(counted) == 768
    assert team_pit_stops(engine, 2025, 2025)["stops"].sum() == 768
