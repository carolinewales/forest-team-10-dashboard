"""Points tie out: each team's race-by-race points (Grands Prix plus sprints) against its official season total.

Anne's one hard rule is that every points figure matches the official standings. The screens read
points straight from the official table; this check shows they also add up race by race, and names
the reason wherever a season's official figure differs.
"""

from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from dashboard import metrics
from tests.conftest import scalar

ROOT = Path(__file__).resolve().parents[1]

# Independent answer: start from the teams in the official table and add up each one's
# Grand Prix and sprint points with separate subqueries (no UNION, no shared CTEs).
INDEPENDENT = """
SELECT t.year, t.constructor_id,
       (SELECT SUM(s.points) FROM season_constructor_standing s
         WHERE s.year = t.year AND s.constructor_id = t.constructor_id) AS official,
       COALESCE((SELECT SUM(x.points) FROM race_result x JOIN race r ON r.id = x.race_id
                  WHERE r.year = t.year AND x.constructor_id = t.constructor_id), 0)
     + COALESCE((SELECT SUM(x.points) FROM sprint_race_result x JOIN race r ON r.id = x.race_id
                  WHERE r.year = t.year AND x.constructor_id = t.constructor_id), 0) AS race_points
FROM (SELECT DISTINCT year, constructor_id FROM season_constructor_standing
      WHERE year BETWEEN 2000 AND 2025) t
ORDER BY t.year, t.constructor_id
"""


def test_tie_out_equals_an_independent_sql_answer(engine):
    got = metrics.points_tie_out(engine, 2000, 2025)
    want = pd.read_sql(INDEPENDENT, engine)
    got = got.sort_values(["year", "constructor_id"]).reset_index(drop=True)
    assert list(got.columns) == ["year", "constructor_id", "team", "official", "race_points", "difference"]
    assert got[["year", "constructor_id"]].equals(want[["year", "constructor_id"]])
    assert (got.official.astype(float) - want.official.astype(float)).abs().max() < 1e-9
    assert (got.race_points.astype(float) - want.race_points.astype(float)).abs().max() < 1e-9
    assert ((got.race_points - got.official) - got.difference).abs().max() < 1e-9


def test_2025_every_team_ties_out(engine):
    tie = metrics.points_tie_out(engine, 2025, 2025)
    assert len(tie) == 10
    assert (tie.difference == 0).all()


def test_2000_to_2025_twenty_two_of_twenty_six_seasons_tie_out(engine):
    tie = metrics.points_tie_out(engine, 2000, 2025)
    clean = tie.groupby("year").difference.apply(lambda d: (d == 0).all())
    assert clean.sum() == 22 and len(clean) == 26
    assert clean[~clean].index.tolist() == [2000, 2007, 2018, 2020]


# Each season's gap (race-by-race points minus official) and the words its chip uses.
GAPS = [
    (2000, "mclaren", 10, "points deducted (10)"),
    (2007, "mclaren", 218, metrics.NOTE_2007),
    (2018, "force-india", 59, "59"),
    (2020, "racing-point", 15, "points deducted (15)"),
]


@pytest.mark.parametrize("year, team, gap, words", GAPS)
def test_each_gap_since_2000_has_its_size_and_a_named_reason(engine, year, team, gap, words):
    tie = metrics.points_tie_out(engine, year, year)
    off = tie[tie.difference != 0]
    assert off.constructor_id.tolist() == [team]  # the only team that season that does not add up
    assert off.difference.iloc[0] == gap
    assert words in metrics.TIE_OUT_REASONS[(year, team)]


def test_2007_reason_is_the_existing_2007_note():
    assert metrics.TIE_OUT_REASONS[(2007, "mclaren")] == metrics.NOTE_2007
    assert metrics.NOTE_2007 == ("2007: McLaren won 8 of 17 races but was excluded from the championship, "
                                 "so its wins are not in the top-3 share.")


def test_reasons_cover_exactly_the_four_seasons_since_2000():
    assert sorted(metrics.TIE_OUT_REASONS) == [(2000, "mclaren"), (2007, "mclaren"),
                                               (2018, "force-india"), (2020, "racing-point")]


def test_2018_force_india_is_one_id_split_by_the_mid_season_change(engine):
    # Both 2018 entries share the id force-india, so the check adds them up as one team:
    # the 59 race points before the change (rounds 1-12) are the whole gap, and the 52 after
    # (rounds 13-21, from the Belgian GP) equal the official 7th-place entry.
    rows = pd.read_sql("SELECT position_text, points FROM season_constructor_standing "
                       "WHERE year = 2018 AND constructor_id = 'force-india' ORDER BY position_display_order",
                       engine)
    assert rows.values.tolist() == [["7", 52.0], ["EX", 0.0]]
    by_half = """
        SELECT COALESCE(SUM(x.points), 0) FROM race_result x JOIN race r ON r.id = x.race_id
        WHERE r.year = 2018 AND x.constructor_id = 'force-india' AND r.round {} 13"""
    assert scalar(engine, by_half.format("<")) == 59
    assert scalar(engine, by_half.format(">=")) == 52
    assert scalar(engine, "SELECT COUNT(*) FROM sprint_race_result x JOIN race r ON r.id = x.race_id "
                          "WHERE r.year = 2018") == 0


# ---- On screen --------------------------------------------------------------------------------

def tie_chips(app):
    return [m.value for m in app.markdown if 'class="tie' in m.value]


def market(season):
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=90).run()
    app.switch_page(str(ROOT / "sandbox" / "market.py")).run()
    app.selectbox(key="mk_season").set_value(season).run()
    assert not app.exception
    return app


@pytest.mark.usefixtures("fresh_app_state")
def test_market_chip_says_every_team_ties_out_in_2025(engine):
    chips = tie_chips(market(2025))
    assert any("TIES OUT" in c and "10 of 10 teams" in c for c in chips)
    # The seasons line under the top-3 share, default 2000-2025.
    assert any("22 of 26 seasons" in c and "2000, 2007, 2018, 2020" in c for c in chips)


@pytest.mark.usefixtures("fresh_app_state")
@pytest.mark.parametrize("year, team, gap, words", GAPS)
def test_market_chip_names_the_reason_in_each_season_that_differs(engine, year, team, gap, words):
    chips = tie_chips(market(year))
    reason = metrics.TIE_OUT_REASONS[(year, team)]
    season_chip = [c for c in chips if "OFFICIAL" in c]
    assert len(season_chip) == 1
    assert reason in season_chip[0]


@pytest.mark.usefixtures("fresh_app_state")
def test_cover_tie_line_counts_the_teams_that_add_up(engine):
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=90).run()
    app.switch_page(str(ROOT / "sandbox" / "cover.py")).run()
    assert not app.exception
    assert any("10 of 10 teams" in c for c in tie_chips(app))
