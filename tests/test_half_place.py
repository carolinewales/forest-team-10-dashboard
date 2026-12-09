"""Race day: the 'why half a place?' note, and the two figures behind it."""

from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from dashboard import metrics
from tests.conftest import scalar

ROOT = Path(__file__).resolve().parents[1]


def test_season_place_value_reconciles(engine):
    pv = metrics.season_place_value(engine, 2025).iloc[0]
    assert pv.races == scalar(engine, "SELECT COUNT(*) FROM race WHERE year = 2025") == 24
    p6 = scalar(engine, "SELECT AVG(COALESCE(points,0)) FROM race_result rr JOIN race r ON r.id = rr.race_id "
                        "WHERE r.year = 2025 AND position_number = 6")
    p11 = scalar(engine, "SELECT AVG(COALESCE(points,0)) FROM race_result rr JOIN race r ON r.id = rr.race_id "
                         "WHERE r.year = 2025 AND position_number = 11")
    assert pv.points_per_place == pytest.approx((float(p6) - float(p11)) / 5)


def test_chasing_pack_gaps_reconcile(engine):
    gaps = metrics.chasing_pack_gaps(engine, 2010, 2025)
    # Independently: per season, the chasing pack's points in standings order, differenced.
    for year in (2010, 2025):
        pts = [float(p) for p in metrics.chasing_pack(engine, year).points]
        assert gaps[gaps.year == year].gap.astype(float).tolist() == pytest.approx(
            [a - b for a, b in zip(pts, pts[1:])])
    assert len(gaps) == 105 and gaps.gap.median() == 20


@pytest.mark.usefixtures("fresh_app_state")
def test_race_day_explains_the_half_place_bar(engine):
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=90).run()
    app.switch_page(str(ROOT / "sandbox" / "race_day.py")).run()
    assert not app.exception
    note = [m.value for m in app.markdown if "Why half a place?" in m.value]
    assert len(note) == 1
    pv = metrics.season_place_value(engine, 2025).iloc[0]
    gaps = metrics.chasing_pack_gaps(engine, 2010, 2025).gap
    bar = 0.5 * 24 * 2 * pv.points_per_place
    assert "24-race season (2025)" in note[0] and f"about {bar:.0f} points" in note[0]
    assert f"{(gaps <= bar).mean():.0%} of chasing-pack gaps since 2010" in note[0]
    assert "Faster stops' +0.16" in note[0]
