"""F1 Market page, Dynasties (4c, 4d): the median run keeps its half, and tied longest runs are all named.

Same answers as the team app (tests/test_market_screen.py), from the same helpers.
"""

import base64
import json
from pathlib import Path

import numpy as np
import pytest
from streamlit.testing.v1 import AppTest

from dashboard import charts

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.usefixtures("fresh_app_state")
RED = "#E10600"


def market(seasons):
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=90).run()
    app.switch_page(str(ROOT / "sandbox" / "market.py")).run()
    app.slider(key="mk_seasons").set_value(seasons).run()
    assert not app.exception
    return app


def html(app):
    return "\n".join(m.value for m in app.markdown)


def runs_chart_colors(app):
    """Bar colors of the Dynasties timeline: the plotly chart with horizontal bars and a base."""
    for chart in app.get("plotly_chart"):
        for trace in json.loads(chart.proto.spec)["data"]:
            if trace.get("type") == "bar" and trace.get("orientation") == "h" and "base" in trace:
                return trace["marker"]["color"]
    raise AssertionError("no Dynasties chart")


def test_median_run_keeps_the_half_on_the_f1_page(engine):
    page = html(market((1980, 1981)))
    assert charts.fmt(2.5, "seasons") == "2.5 seasons"
    assert "2.5<small>seasons</small>" in page  # the median tile
    assert "Median run 2.5 seasons" in page  # the Dynasties caption


def test_tied_longest_runs_are_all_named_and_highlighted(engine):
    app = market((1980, 1981))
    assert "Williams and Renault tie for the longest run, at 3 seasons each" in html(app)
    assert runs_chart_colors(app).count(RED) == 2  # both tied runs in the accent color


def test_single_longest_run_still_reads_as_before(engine):
    app = market((2000, 2025))
    page = html(app)
    assert "Ferrari's 15-season run is the longest" in page
    assert "4<small>seasons</small>" in page and "Median run 4 seasons" in page
    assert runs_chart_colors(app).count(RED) == 1


def values(v):
    """A plotly array: a plain list, or packed as {"dtype", "bdata"}."""
    if isinstance(v, dict):
        return np.frombuffer(base64.b64decode(v["bdata"]), dtype=v["dtype"]).tolist()
    return list(v)


@pytest.mark.parametrize("seasons", [(1980, 1981), (2000, 2025)])
def test_every_run_bar_and_its_length_label_fit_inside_the_chart(engine, seasons):
    app = market(seasons)
    for chart in app.get("plotly_chart"):
        spec = json.loads(chart.proto.spec)
        bars = [t for t in spec["data"] if t.get("type") == "bar" and "base" in t]
        if not bars:
            continue
        ends = [b + x for b, x in zip(values(bars[0]["base"]), values(bars[0]["x"]))]
        right = spec["layout"]["xaxis"]["range"][1]
        assert right - max(ends) >= 1.5  # room for the outside label ("15", or "10 ▶")
        return
    raise AssertionError("no Dynasties chart")
