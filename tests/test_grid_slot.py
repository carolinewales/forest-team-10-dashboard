"""Issue #7, question 1b: results by starting grid slot (AC-2, AC-3).

Starter: position_text not DNS, DNQ, DNP or EX. Grid slot: grid_position_number
(pit-lane starts, with no number, are left out). Average finish counts
classified finishers only (position_number not null).
"""

import pytest

from dashboard.metrics import grid_slot_results
from tests.conftest import scalar

STARTER = "rr.position_text NOT IN ('DNS', 'DNQ', 'DNP', 'EX')"


def test_ac2_grid_slot_reconciles(engine):
    """Every slot's figures equal independent SQL answers, 2000-2025."""
    df = grid_slot_results(engine, 2000, 2025).set_index("slot")
    assert list(df.index) == list(range(1, 21))
    for slot in (1, 7, 15, 20):
        base = (f"FROM race_result rr JOIN race r ON r.id = rr.race_id WHERE {STARTER} "
                "AND rr.grid_position_number = :slot AND r.year BETWEEN 2000 AND 2025")
        p = {"slot": slot}
        starters = scalar(engine, f"SELECT COUNT(*) {base}", p)
        wins = scalar(engine, f"SELECT COUNT(*) {base} AND rr.position_number = 1", p)
        podiums = scalar(engine, f"SELECT COUNT(*) {base} AND rr.position_number <= 3", p)
        avg = scalar(engine, f"SELECT AVG(rr.position_number) {base}", p)
        row = df.loc[slot]
        assert row.starters == starters
        assert row.avg_finish == pytest.approx(float(avg))
        assert row.win_rate == pytest.approx(wins / starters)
        assert row.podium_rate == pytest.approx(podiums / starters)


def test_ac2_grid_slot_one_2025(engine):
    row = grid_slot_results(engine, 2025, 2025).set_index("slot").loc[1]
    assert row.starters == 24
    assert round(row.avg_finish, 2) == 1.65
    assert (row.wins, round(row.win_rate, 3)) == (16, 0.667)
    assert (row.podiums, round(row.podium_rate, 3)) == (20, 0.833)


def test_ac3_grid_slot_twenty_2025(engine):
    row = grid_slot_results(engine, 2025, 2025).set_index("slot").loc[20]
    assert row.starters == 9
    assert round(row.avg_finish, 2) == 15.00
    assert row.win_rate == 0
    assert row.podium_rate == 0
