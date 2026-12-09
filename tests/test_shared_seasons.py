"""One season range for the whole F1 app: a range chosen on one page carries to the others, so the
two packages are never compared over different years by accident."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
PAGES = ROOT / "sandbox"
pytestmark = pytest.mark.usefixtures("fresh_app_state")


def open_page(app, page, key):
    app.switch_page(str(PAGES / page)).run()
    assert not app.exception, app.exception
    return app.slider(key=key)


def test_a_range_chosen_on_one_page_carries_to_the_others(engine):
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=90).run()
    assert open_page(app, "market.py", "mk_seasons").value == (2000, 2025)  # the default

    open_page(app, "market.py", "mk_seasons").set_value((2010, 2020)).run()
    assert open_page(app, "q1_saturday.py", "sat_seasons").value == (2010, 2020)
    assert open_page(app, "race_day.py", "rd_seasons").value == (2010, 2020)


def test_race_day_starts_at_1994_without_losing_earlier_years(engine):
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=90).run()
    open_page(app, "market.py", "mk_seasons").set_value((1980, 2020)).run()
    assert open_page(app, "race_day.py", "rd_seasons").value == (1994, 2020)  # pit stop data starts in 1994
    assert open_page(app, "q1_saturday.py", "sat_seasons").value == (1980, 2020)  # still 1980 elsewhere
