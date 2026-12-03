"""Issue #20: the Saturday season slider (AC-5), and AC-1 to AC-4 reached by moving it."""

import pytest

from tests.test_saturday_screen import open_app, slot_row, tile


def test_ac5_saturday_slider(engine):
    slider = open_app().slider(key="saturday_seasons")
    assert (slider.min, slider.max) == (1958, 2025)
    assert slider.value == (2000, 2025)


def test_ac1_to_ac4_saturday_2025_filtered(engine):
    at = open_app()
    before = tile(at, "Races won from pole")
    at.slider(key="saturday_seasons").set_value((2025, 2025)).run()
    assert not at.exception, at.exception

    # Moving the slider changes what the screen shows: the 2025 row's starters, not 2000-2025's.
    assert slot_row(at, 1)["Starters"] == 24
    assert tile(at, "Races won from pole") == before == "66.7%"  # latest season is 2025 either way
    s20 = slot_row(at, 20)
    assert (s20["Starters"], s20["Win rate"], s20["Podium rate"]) == (9, 0, 0)
    assert s20["Average finish"] == pytest.approx(15.00, abs=0.005)
    s1 = slot_row(at, 1)
    assert s1["Average finish"] == pytest.approx(1.65, abs=0.005)
    assert (round(s1["Win rate"], 3), round(s1["Podium rate"], 3)) == (0.667, 0.833)
    assert tile(at, "Points rate, 11th or lower") == "22.4%"
    assert tile(at, "Podium rate, 11th or lower") == "0.9%"
