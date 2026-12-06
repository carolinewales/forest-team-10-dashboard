"""Issue #15: the Saturday screen (AC-1 to AC-4), plus the grid-slot finish grid behind 1b.

The screen tests drive the real app with the seasons set to 2025-2025 and read
the tiles and the grid-slot table a viewer sees.
"""

import tomllib
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from dashboard.metrics import grid_finish_probabilities
from tests.conftest import SECRETS, scalar

APP = Path(__file__).resolve().parent.parent / "team_app.py"  # the team screens; streamlit_app.py opens the F1 design


def open_app():
    """The real app, connected to the team database, as a viewer first sees it."""
    # test_db_settings loads a secrets file with a fake host into this process, and the
    # connection to it stays cached; start clean. shortcut: _reset is Streamlit-private.
    # Imported here: importing these at collection time breaks test_db_settings.
    import streamlit as st
    from streamlit.runtime.secrets import secrets_singleton

    secrets_singleton._reset()
    st.cache_resource.clear()
    st.cache_data.clear()
    at =AppTest.from_file(str(APP), default_timeout=120)
    at.secrets["connections"] = tomllib.loads(SECRETS.read_text())["connections"]
    at.run()
    assert not at.exception, at.exception
    return at


@pytest.fixture(scope="module")
def saturday_2025(engine):  # engine: skips these tests when there are no secrets
    at = open_app()
    at.slider(key="saturday_seasons").set_value((2025, 2025)).run()
    assert not at.exception, at.exception
    return at


def tile(at, label):
    return next(m.value for m in at.metric if m.label == label)


def slot_row(at, slot):
    table = at.dataframe[0].value.set_index("Grid slot")
    return table.loc[slot]


def test_ac1_saturday_screen(saturday_2025):
    assert tile(saturday_2025, "Races won from pole") == "66.7%"


def test_ac2_saturday_screen(saturday_2025):
    row = slot_row(saturday_2025, 1)
    assert row["Starters"] == 24
    assert row["Average finish"] == pytest.approx(1.65, abs=0.005)
    assert round(row["Win rate"], 3) == 0.667
    assert round(row["Podium rate"], 3) == 0.833


def test_ac3_saturday_screen(saturday_2025):
    row = slot_row(saturday_2025, 20)
    assert row["Starters"] == 9
    assert row["Average finish"] == pytest.approx(15.00, abs=0.005)
    assert (row["Win rate"], row["Podium rate"]) == (0, 0)


def test_ac4_saturday_screen(saturday_2025):
    assert tile(saturday_2025, "Points rate, 11th or lower") == "22.4%"
    assert tile(saturday_2025, "Podium rate, 11th or lower") == "0.9%"


def test_grid_finish_probabilities_reconcile(engine):
    """Each cell equals an independent count over that slot's starters, 2025."""
    base = ("FROM race_result rr JOIN race r ON r.id = rr.race_id "
            "WHERE rr.position_text NOT IN ('DNS', 'DNQ', 'DNP', 'EX') "
            "AND r.year = 2025 AND rr.grid_position_number = :s")
    cells = grid_finish_probabilities(engine, 2025, 2025).set_index(["start_slot", "finish_slot"])
    assert len(cells) == 400  # every start slot 1-20 by finish slot 1-20
    for s in (1, 10, 20):
        starters = scalar(engine, f"SELECT COUNT(*) {base}", {"s": s})
        for f in (1, 5, 15):
            n = scalar(engine, f"SELECT COUNT(*) {base} AND rr.position_number = :f", {"s": s, "f": f})
            assert cells.loc[(s, f), "probability"] == pytest.approx(n / starters)
    # Grid cell (slot 1, finish 1) is the win rate the table shows: 16 of 24 (AC-2).
    assert cells.loc[(1, 1), "probability"] == pytest.approx(16 / 24)
