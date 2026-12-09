"""Market, "Who would buy which package": each chasing team's start, finish, places gained and breakdown rate
(metrics.team_race_profile) reconcile with the raw race rows, and the rule (metrics.package_fit) reads as stated."""

from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from dashboard import metrics
from dashboard.metrics import MECHANICAL, read_sql

ROOT = Path(__file__).resolve().parents[1]

# Independent road: every 2025 race row, aggregated in pandas rather than SQL.
RAW_2025 = """
SELECT rr.constructor_id, rr.position_text, rr.position_number, rr.grid_position_number, rr.reason_retired
FROM race_result rr JOIN race r ON r.id = rr.race_id
WHERE r.year = 2025
"""


def test_team_race_profile_reconciles_2025(engine):
    raw = read_sql(engine, RAW_2025)
    starters = raw[~raw.position_text.isin(["DNS", "DNQ", "DNP", "EX"])]
    gained = starters[starters.position_number.notna() & (starters.grid_position_number > 0)]
    expected = pd.DataFrame({
        "starters": starters.groupby("constructor_id").size(),
        "avg_grid": starters[starters.grid_position_number > 0].groupby("constructor_id").grid_position_number.mean(),
        "avg_finish": starters.groupby("constructor_id").position_number.mean(),
        "places_gained": (gained.grid_position_number - gained.position_number).groupby(gained.constructor_id).mean(),
        "mech": starters.reason_retired.isin(MECHANICAL).groupby(starters.constructor_id).sum(),
    })
    shown = metrics.team_race_profile(engine, 2025).set_index("constructor_id")
    assert len(shown) == len(expected) == 10
    for col in expected:
        assert shown[col].astype(float).sort_index().tolist() == pytest.approx(
            expected[col].astype(float).sort_index().tolist()), col
    assert shown["mech_rate"].tolist() == pytest.approx((shown["mech"] / shown["starters"]).tolist())


def test_package_fit_reads_as_stated():
    profile = pd.DataFrame({
        "constructor_id": ["gains", "breaks", "slow", "neither"],
        "starters": [10, 10, 10, 10], "mech": [0, 3, 0, 0], "places_gained": [1.5, -0.5, -1.0, -0.2],
    }).assign(mech_rate=lambda d: d.mech / d.starters)
    stops = pd.DataFrame({"constructor_id": ["gains", "breaks", "slow", "neither"],
                          "median_stop": [2.4, 2.4, 3.1, 2.4]})
    fit, field_mech, field_stop = metrics.package_fit(profile, stops)
    assert field_mech == pytest.approx(3 / 40) and field_stop == 2.4
    got = fit.set_index("constructor_id")[["qualifying", "race_day"]].to_dict("index")
    assert got == {"gains": {"qualifying": True, "race_day": False},   # gains places on Sunday
                   "breaks": {"qualifying": False, "race_day": True},  # breaks down more than the field
                   "slow": {"qualifying": False, "race_day": False},   # slower stops alone do not decide
                   "neither": {"qualifying": False, "race_day": False}}


@pytest.mark.usefixtures("fresh_app_state")
def test_market_shows_who_would_buy_which_package(engine):
    app = AppTest.from_file(str(ROOT / "streamlit_app.py"), default_timeout=90).run()
    app.switch_page(str(ROOT / "sandbox" / "market.py")).run()
    assert not app.exception, app.exception
    tables = [d.value for d in app.dataframe if "would_buy" in d.value.columns]
    assert len(tables) == 1
    table = tables[0]
    assert len(table) == 7 and table.iloc[0]["team"] == "Ferrari"  # the 2025 chasing pack, Ferrari to Alpine
    assert set(table["would_buy"]) <= {"Qualifying", "Race day", "Either", "Neither"}
