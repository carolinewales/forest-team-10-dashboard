"""Review of #16: with one season selected, a tile has nothing to compare with, so it shows only its rate."""

from tests.test_reliability_screen import open_race_day
from tests.test_saturday_screen import open_app


def test_single_season_tiles_show_no_comparison(engine):
    race_day = open_race_day(2025, 2025)
    # The third tile (#17) compares faster with slower stoppers, not one season with another, so it keeps its delta.
    assert [(m.value, m.delta) for m in race_day.metric] == [
        ("3.2%", ""), ("2.1%", ""), ("0.67", "+0.13 vs slower")]

    saturday = open_app()
    assert all("vs range average" in m.delta for m in saturday.metric)  # several seasons: still compared
    saturday.slider(key="saturday_seasons").set_value((2025, 2025)).run()
    assert not saturday.exception, saturday.exception
    assert [(m.value, m.delta) for m in saturday.metric] == [("66.7%", ""), ("22.4%", ""), ("0.9%", "")]
