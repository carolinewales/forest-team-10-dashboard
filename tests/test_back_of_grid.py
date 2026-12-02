"""Issue #8, question 1c: back-of-grid (grid slot 11 or lower) points and podium rates (AC-4).

Starter: position_text not DNS, DNQ, DNP or EX. Points finish: points > 0.
Podium: position_number <= 3.
"""

import pytest

from dashboard.metrics import back_of_grid_rates
from tests.conftest import scalar

BASE = ("FROM race_result rr JOIN race r ON r.id = rr.race_id "
        "WHERE rr.position_text NOT IN ('DNS', 'DNQ', 'DNP', 'EX') "
        "AND rr.grid_position_number >= 11")


def test_ac4_back_of_grid_reconciles(engine):
    """Each season's figures equal independent SQL answers, 2000-2025."""
    df = back_of_grid_rates(engine, 2000, 2025).set_index("year")
    assert list(df.index) == list(range(2000, 2026))
    for year in range(2000, 2026):
        p = {"y": year}
        starters = scalar(engine, f"SELECT COUNT(*) {BASE} AND r.year = :y", p)
        pts = scalar(engine, f"SELECT COUNT(*) {BASE} AND r.year = :y AND rr.points > 0", p)
        pod = scalar(engine, f"SELECT COUNT(*) {BASE} AND r.year = :y AND rr.position_number <= 3", p)
        row = df.loc[year]
        assert row.starters == starters
        assert row.points_finishes == pts
        assert row.podiums == pod
        assert row.points_rate == pytest.approx(pts / starters)
        assert row.podium_rate == pytest.approx(pod / starters)


def test_ac4_back_of_grid_rates_2025(engine):
    row = back_of_grid_rates(engine, 2025, 2025).set_index("year").loc[2025]
    assert row.starters == 214
    assert (row.points_finishes, round(row.points_rate, 3)) == (48, 0.224)
    assert (row.podiums, round(row.podium_rate, 3)) == (2, 0.009)
