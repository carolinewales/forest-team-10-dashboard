"""The cover shows the database's name and links to Anne's brief, which has its own page, word for word."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.usefixtures("fresh_app_state")
BRIEF = (ROOT / "briefs" / "stakeholder-email.md").read_text(encoding="utf-8")


def the_call():
    """The full app (its page links need the app's navigation), switched to The call page."""
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60).run()
    return app.switch_page(str(ROOT / "sandbox" / "cover.py")).run()


def test_app_opens_on_annes_brief_word_for_word():
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60).run()
    assert not app.exception
    assert [m.value for m in app.markdown if m.value == BRIEF] == [BRIEF]
    assert any("gridline" in m.value for m in app.markdown)  # the database's name, in the header


def test_cover_shows_database_name_and_a_link_to_annes_brief():
    app = the_call()
    assert not app.exception

    assert any("gridline" in c.value for c in app.caption)  # the database's name
    links = [link for link in app.get("page_link") if link.proto.label == "Anne's brief →"]
    assert len(links) == 1 and links[0].proto.page == ""  # "" is the opening page, which is the brief
    assert all("brief" not in e.label.lower() for e in app.expander)  # the brief itself is no longer on the cover
    assert all(m.value != BRIEF for m in app.markdown)


def test_annes_brief_page_shows_the_brief_word_for_word():
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60).run()
    app.switch_page(str(ROOT / "sandbox" / "brief.py")).run()
    assert not app.exception
    assert [m.value for m in app.markdown if m.value == BRIEF] == [BRIEF]  # word for word, once


def test_cover_median_run_uses_the_seasons_format_that_keeps_the_half(engine):
    from dashboard import charts, metrics

    runs = metrics.top3_runs(engine, 2000, 2025)  # the cover's seasons
    want = "<small>".join(charts.fmt(runs["length"].median(), "seasons").split(" ")) + "</small>"
    assert charts.fmt(2.5, "seasons") == "2.5 seasons"  # the format keeps a half
    app = the_call()
    assert not app.exception
    tiles = [m.value for m in app.markdown if "Typical top-3 stay" in m.value]
    assert len(tiles) == 1 and f'<div class="val">{want}</div>' in tiles[0]
    assert want == "4<small>seasons</small>"


def test_cover_opens_after_a_deploy_left_old_code_in_memory(monkeypatch):
    """8 Dec: after #57 deployed, the live app kept its old dashboard.metrics and the cover crashed
    (AttributeError: points_tie_out). The app must import the code as it is on disk."""
    import sys
    import types

    import dashboard

    stale = types.ModuleType("dashboard.metrics")  # the old copy: no points_tie_out
    stale.__file__ = str(ROOT / "dashboard" / "metrics.py")
    monkeypatch.setitem(sys.modules, "dashboard.metrics", stale)
    monkeypatch.setattr(dashboard, "metrics", stale, raising=False)
    app = the_call()
    assert not app.exception, app.exception


def test_the_call_says_plainly_which_package_to_build():
    """Review, 8 Dec: the page must say what Anne should decide, with the numbers behind it."""
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60).run()
    app.switch_page(str(ROOT / "sandbox" / "cover.py")).run()
    assert not app.exception
    calls = [m.value for m in app.markdown if "Our recommendation" in m.value]
    assert len(calls) == 1
    assert "build the Qualifying package" in calls[0]
    assert "3 of 3 of its numbers back it" in calls[0] and "Race-day package: 0 of 3" in calls[0]
    assert "5 of " in calls[0] and "(against 4)" in calls[0]  # likely buyers, as in Who buys it


def test_pole_win_average_is_one_figure_on_every_page():
    """Review, 8 Dec: The call said 51.4% and the Qualifying page 51.7% for the same thing."""
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=90).run()
    app.switch_page(str(ROOT / "sandbox" / "cover.py")).run()
    assert not app.exception
    assert any("average 51.4%" in m.value for m in app.markdown)
    app.switch_page(str(ROOT / "sandbox" / "q1_saturday.py")).run()
    assert not app.exception
    text = " ".join(m.value for m in app.markdown) + " ".join(c.value for c in app.caption)
    assert "the car starting first won 51.4%" in text and "Average over 2000–2025: 51.4%" in text
    assert "51.7%" not in text
