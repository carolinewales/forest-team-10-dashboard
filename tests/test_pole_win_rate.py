"""Issue #6: pole-win rate by season (question 1a)."""

from conftest import scalar
from dashboard.metrics import pole_win_rate

# Independent road: count from the race table with EXISTS, not by grouping race_result.
POLE_WINS_SQL = """
SELECT COUNT(*) FROM race r
WHERE r.year BETWEEN :a AND :b
  AND EXISTS (SELECT 1 FROM race_result x
              WHERE x.race_id = r.id AND x.grid_position_number = 1 AND x.position_number = 1)
"""
RACES_SQL = "SELECT COUNT(*) FROM race WHERE year BETWEEN :a AND :b"


def test_ac1_pole_win_rate_reconciles(engine):
    on_screen = pole_win_rate(engine, 2000, 2025)
    p = {"a": 2000, "b": 2025}
    assert int(on_screen["pole_wins"].sum()) == scalar(engine, POLE_WINS_SQL, p)
    assert int(on_screen["races"].sum()) == scalar(engine, RACES_SQL, p)


def test_ac1_pole_win_rate_2025(engine):
    row = pole_win_rate(engine, 2025, 2025).iloc[0]
    assert int(row["pole_wins"]) == 16
    assert int(row["races"]) == 24
    assert round(float(row["pole_win_rate"]) * 100, 1) == 66.7
