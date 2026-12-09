"""Race day, What breaks: the headline compares breakdowns before and since 2014."""

import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from dashboard import metrics
from tests.conftest import scalar

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sandbox"))
import q2_q4_data as q  # noqa: E402


def mechanical_retirements(engine, a, b):
    """Independent count of starters retiring for a mechanical reason (spec.md lists), seasons a to b."""
    return scalar(engine, "SELECT COUNT(*) FROM race_result rr JOIN race r ON r.id = rr.race_id "
                          "WHERE rr.reason_retired = ANY(:mech) AND r.year BETWEEN :a AND :b "
                          "AND rr.position_text NOT IN ('DNS', 'DNQ', 'DNP', 'EX')",  # spec: a starter
                  {"mech": metrics.MECHANICAL, "a": a, "b": b})


def test_era_counts_reconcile(engine):
    pre, post = q.load_causes(engine, 2000, 2013), q.load_causes(engine, 2014, 2025)
    every = q.load_causes(engine, 2000, 2025)
    assert pre.n.sum() + post.n.sum() == every.n.sum()
    assert pre.n.sum() == mechanical_retirements(engine, 2000, 2013)
    assert post.n.sum() == mechanical_retirements(engine, 2014, 2025)


@pytest.mark.usefixtures("fresh_app_state")
def test_what_breaks_headline_compares_the_eras(engine):
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=90).run()
    app.switch_page(str(ROOT / "sandbox" / "race_day.py")).run()
    assert not app.exception
    html = " ".join(m.value for m in app.markdown)
    pre, post = q.load_causes(engine, 2000, 2013), q.load_causes(engine, 2014, 2025)
    assert (f"Breakdowns are rarer and spread out: {pre.n.sum() / 14:.0f} a season before 2014, "
            f"{post.n.sum() / 12:.0f} a season since") in html
    assert "no single weak part is left to fix" in html
