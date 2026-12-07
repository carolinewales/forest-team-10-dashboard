"""The cover shows the database's name and Anne's brief word for word, in a box closed by default."""

from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
BRIEF = (ROOT / "briefs" / "stakeholder-email.md").read_text(encoding="utf-8")


@pytest.fixture(autouse=True)
def fresh_app_state():
    # Streamlit keeps the secrets file it read first, the connection and the answers between
    # runs; start and end clean so this test and the no-password test never see each other's.
    def reset():
        st.secrets._reset()
        st.cache_resource.clear()
        st.cache_data.clear()

    reset()
    yield
    reset()


def test_cover_shows_database_name_and_brief_word_for_word_closed_by_default():
    # The full app opens on the cover (its page links need the app's navigation).
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=60).run()
    assert not app.exception

    boxes = [e for e in app.expander if "brief" in e.label.lower()]
    assert len(boxes) == 1
    box = boxes[0]
    assert "gridline" in box.label  # the database's name, visible while the box is closed
    assert box.proto.expanded is False  # closed by default, so the cover keeps its look
    assert [m.value for m in box.markdown] == [BRIEF]  # the brief, word for word
