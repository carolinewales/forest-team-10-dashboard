"""Issue #21: the Race day season slider (AC-12), and AC-6, AC-8, AC-9, AC-11 reached by moving it."""

from tests.test_pit_crew_screen import dot
from tests.test_reliability_screen import open_race_day
from tests.test_saturday_screen import open_app, tile


def open_race_day_as_first_shown():
    """The Race day screen as it first opens, slider untouched."""
    at = open_app()
    pages = {p["page_name"]: page_hash for page_hash, p in at._registered_pages.items()}  # see open_race_day
    at._page_hash = pages["Race day"]
    at.run()
    assert not at.exception, at.exception
    return at


def test_ac12_race_day_slider(engine):
    slider = open_race_day_as_first_shown().slider(key="race_day_seasons")
    assert (slider.min, slider.max) == (1994, 2025)
    assert slider.value == (2000, 2025)


def test_ac6_ac8_reliability_filtered(engine):
    at = open_race_day(2000, 2025)
    takeaway = at.markdown[0].value
    assert "24.6% (2000)" in takeaway and "3.2% (2025)" in takeaway  # AC-6
    at.slider(key="race_day_seasons").set_value((2025, 2025)).run()
    assert not at.exception, at.exception
    assert tile(at, "Top-10 starters' mechanical rate") == "2.1%"  # AC-8
    assert "24.6%" not in at.markdown[0].value  # moving the slider drops 2000 from the screen


def test_ac9_ac11_pit_crew_filtered(engine):
    at = open_race_day_as_first_shown()
    at.slider(key="race_day_seasons").set_value((2025, 2025)).run()
    assert not at.exception, at.exception
    label, x, y = dot(at, "McLaren")  # AC-9
    assert (x, y) == (23.113, 1) and "81" in label
    _, x, y = dot(at, "Williams")
    assert (x, y) == (23.834, 5)
    assert tile(at, "Places gained, faster stoppers") == "0.67"  # AC-11
    assert any("Faster stoppers gained 0.67 places, slower 0.54" in h.value for h in at.subheader)
