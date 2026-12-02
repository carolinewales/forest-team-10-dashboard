"""Issue #13, question 4b: the chasing pack and each team's gap to 3rd (AC-15, AC-16).

Gap to 3rd: the 3rd-placed team's points minus the team's points, for every team in 4th or lower (spec.md).
"""

from dashboard.metrics import chasing_pack, read_sql

RAW = """SELECT constructor_id, position_number, points
         FROM season_constructor_standing WHERE year = :year"""


def independent(engine, year):
    """Raw standings in; the pack and gaps worked out in Python, not SQL."""
    raw = read_sql(engine, RAW, {"year": year})
    third = raw.loc[raw["position_number"] == 3, "points"].iloc[0]
    pack = raw[raw["position_number"] >= 4].copy()
    pack["gap"] = third - pack["points"]
    return pack.set_index("constructor_id")


def test_ac15_chasing_pack_reconciles(engine):
    for year in (1990, 2010, 2025):
        df = chasing_pack(engine, year).set_index("constructor_id")
        expected = independent(engine, year)
        assert set(df.index) == set(expected.index)
        for team, row in expected.iterrows():
            assert df.loc[team, "position"] == row["position_number"]
            assert df.loc[team, "gap"] == row["gap"]


def test_ac15_chasing_pack_2025(engine):
    df = chasing_pack(engine, 2025)
    assert len(df) == 7
    first, last = df.iloc[0], df.iloc[-1]
    assert (first["team"], first["position"], first["points"], first["gap"]) == ("Ferrari", 4, 398, 53)
    assert (last["team"], last["position"], last["points"], last["gap"]) == ("Alpine", 10, 22, 429)


def test_ac16_chasing_points_official(engine):
    for year in (1990, 2010, 2025):
        df = chasing_pack(engine, year).set_index("constructor_id")
        expected = independent(engine, year)
        for team, row in expected.iterrows():
            assert df.loc[team, "points"] == row["points"]
