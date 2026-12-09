"""Race day, Pit wall: the headline says how often the champion had a top-3 pit crew."""

import sys
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sandbox"))
import q2_q4_data as q  # noqa: E402


def test_champion_top3_count_reconciles(engine):
    ts = q.load_team_stops(engine).dropna(subset=["position"])
    seasons = hits = 0
    for year in range(2000, 2026):  # plain recount: champion's crew faster than all but at most two teams
        s = ts[ts.year == year]
        champ = s[s.position == 1]
        if champ.empty:
            continue
        seasons += 1
        hits += (s.median_stop < champ.median_stop.iloc[0]).sum() <= 2
    pw = q.pit_wall_summary(ts, 2000, 2025)
    assert (pw.seasons, pw.champ_top3) == (seasons, hits)
    assert pw.fast_pos < pw.slow_pos  # faster crews finish higher


@pytest.mark.usefixtures("fresh_app_state")
def test_pit_wall_headline_is_the_takeaway(engine):
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=90).run()
    app.switch_page(str(ROOT / "sandbox" / "race_day.py")).run()
    assert not app.exception
    html = " ".join(m.value for m in app.markdown)
    pw = q.pit_wall_summary(q.load_team_stops(engine), 2000, 2025)
    assert (f"Quick pit stops win titles: {pw.champ_top3:.0f} of {pw.seasons:.0f} champions "
            "had a top-3 pit crew") in html
