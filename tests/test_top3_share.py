"""Issue #12: top-3 share of points and wins by season (question 4a)."""

import pytest
from dashboard.metrics import read_sql, team_season_points, top3_share

# Independent road: the championship table as it stood after each season's last
# race (race_constructor_standing), not the season table the screen reads.
FINAL_ROUND = """
WITH last_race AS (
    SELECT DISTINCT ON (year) year, id
    FROM race
    WHERE year BETWEEN :a AND :b
    ORDER BY year, round DESC
), final_table AS (
    SELECT l.year, s.constructor_id, s.position_number, s.points
    FROM last_race l
    JOIN race_constructor_standing s ON s.race_id = l.id
)
"""
POINTS_SQL = FINAL_ROUND + """
SELECT year,
       SUM(points) FILTER (WHERE position_number <= 3) AS top3_points,
       SUM(points) AS all_points
FROM final_table GROUP BY year ORDER BY year
"""
# Wins come from each team's published season total, not from counting race results.
WINS_SQL = FINAL_ROUND + """
SELECT c.year,
       SUM(c.total_race_wins) FILTER (WHERE EXISTS (
           SELECT 1 FROM final_table f
           WHERE f.year = c.year AND f.constructor_id = c.constructor_id
             AND f.position_number <= 3)) AS top3_wins,
       SUM(c.total_race_wins) AS all_wins
FROM season_constructor c
WHERE c.year BETWEEN :a AND :b
GROUP BY c.year ORDER BY c.year
"""
TEAM_POINTS_SQL = FINAL_ROUND + """
SELECT year, constructor_id, SUM(points) AS points
FROM final_table GROUP BY year, constructor_id
"""
ALL_SEASONS = {"a": 1958, "b": 2025}


def test_ac13_top3_share_reconciles(engine):
    on_screen = top3_share(engine, 1958, 2025).set_index("year")
    points = read_sql(engine, POINTS_SQL, ALL_SEASONS).set_index("year")
    wins = read_sql(engine, WINS_SQL, ALL_SEASONS).set_index("year")
    assert list(on_screen.index) == list(range(1958, 2026))
    for year, row in on_screen.iterrows():
        p, w = points.loc[year], wins.loc[year]
        assert float(row["top3_points"]) == pytest.approx(float(p["top3_points"])), year
        assert float(row["all_points"]) == pytest.approx(float(p["all_points"])), year
        assert int(row["top3_wins"]) == int(w["top3_wins"]), year
        assert int(row["all_wins"]) == int(w["all_wins"]), year
        assert float(row["top3_points_share"]) == pytest.approx(
            float(p["top3_points"]) / float(p["all_points"])), year
        assert float(row["top3_win_share"]) == pytest.approx(
            int(w["top3_wins"]) / int(w["all_wins"])), year


def test_ac13_top3_share_2025(engine):
    on_screen = top3_share(engine, 2025, 2025)
    assert len(on_screen) == 1
    row = on_screen.iloc[0]
    assert float(row["top3_points"]) == 1753
    assert float(row["all_points"]) == 2640
    assert round(float(row["top3_points_share"]) * 100, 1) == 66.4
    assert int(row["top3_wins"]) == 24
    assert int(row["all_wins"]) == 24
    assert float(row["top3_win_share"]) == 1.0


def test_ac14_share_range(engine):
    share = top3_share(engine, 2000, 2025).set_index("year")["top3_points_share"].astype(float)
    assert len(share) == 26
    assert share.idxmin() == 2012
    assert round(share.min() * 100, 1) == 61.3
    assert share.idxmax() == 2002
    assert round(share.max() * 100, 1) == 85.5


def test_ac16_points_match_official_standings(engine):
    on_screen = team_season_points(engine, 1958, 2025)
    shown = on_screen.groupby(["year", "constructor_id"])["points"].sum().astype(float).to_dict()
    official = (read_sql(engine, TEAM_POINTS_SQL, ALL_SEASONS)
                .set_index(["year", "constructor_id"])["points"].astype(float).to_dict())
    # Tyrrell was disqualified in 1984: the season table lists it with 0 points,
    # the table after the last race leaves it out.
    official[(1984, "tyrrell")] = 0.0
    assert shown == pytest.approx(official)

    top4 = on_screen[on_screen["year"] == 2025].sort_values("position").head(4)
    assert list(zip(top4["team"], top4["points"].astype(float))) == [
        ("McLaren", 833), ("Mercedes", 469), ("Red Bull", 451), ("Ferrari", 398)]
