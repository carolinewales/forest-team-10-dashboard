"""The cover shows the database's name and links to Anne's brief, which has its own page, word for word."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
pytestmark = pytest.mark.usefixtures("fresh_app_state")
BRIEF = (ROOT / "briefs" / "stakeholder-email.md").read_text(encoding="utf-8")


def test_cover_shows_database_name_and_a_link_to_annes_brief():
    # The full app opens on the cover (its page links need the app's navigation).
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60).run()
    assert not app.exception

    assert any("gridline" in c.value for c in app.caption)  # the database's name
    links = [link for link in app.get("page_link") if link.proto.label == "Anne's brief →"]
    assert len(links) == 1 and links[0].proto.page.endswith("brief")
    assert not app.expander  # the brief itself is no longer on the cover
    assert all(m.value != BRIEF for m in app.markdown)


def test_annes_brief_page_shows_the_brief_word_for_word():
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60).run()
    app.switch_page(str(ROOT / "sandbox" / "brief.py")).run()
    assert not app.exception
    assert [m.value for m in app.markdown if m.value == BRIEF] == [BRIEF]  # word for word, once
