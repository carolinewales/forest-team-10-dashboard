"""Issue #9, questions 2a and 2b: mechanical retirement rates (AC-6, AC-7, AC-8).

Mechanical failure: a starter whose reason_retired is in spec.md's list (a car
part failed). Crashes, punctures, wheel nuts, out of fuel etc. are not.
"""

from dashboard.metrics import MECHANICAL, mechanical_rates
from tests.conftest import scalar

STARTER = "rr.position_text NOT IN ('DNS', 'DNQ', 'DNP', 'EX')"
BASE = f"FROM race_result rr JOIN race r ON r.id = rr.race_id WHERE {STARTER} AND r.year = :year"
MECH = "rr.reason_retired = ANY(:mech)"


def test_ac6_mechanical_rate_reconciles(engine):
    df = mechanical_rates(engine, 2000, 2025).set_index("year")
    assert list(df.index) == list(range(2000, 2026))
    for year in (2000, 2010, 2025):
        p = {"year": year, "mech": MECHANICAL}
        starters = scalar(engine, f"SELECT COUNT(*) {BASE}", p)
        mech = scalar(engine, f"SELECT COUNT(*) {BASE} AND {MECH}", p)
        assert (df.loc[year, "starters"], df.loc[year, "mech"]) == (starters, mech)
        assert df.loc[year, "mech_rate"] == mech / starters


def test_ac6_mechanical_rate_values(engine):
    df = mechanical_rates(engine, 2000, 2025).set_index("year")
    assert (df.loc[2000, "mech"], df.loc[2000, "starters"], round(df.loc[2000, "mech_rate"], 3)) == (91, 370, 0.246)
    assert (df.loc[2025, "mech"], df.loc[2025, "starters"], round(df.loc[2025, "mech_rate"], 3)) == (15, 476, 0.032)


def test_ac7_non_mechanical_excluded(engine):
    excluded = ["Collision", "Accident", "Spun off", "Puncture", "Wheel nut", "Out of fuel"]
    assert not set(excluded) & set(MECHANICAL)
    # Those retirements exist in the data, and none of them is counted.
    p = {"year": 2010, "mech": MECHANICAL, "ex": excluded}
    assert scalar(engine, f"SELECT COUNT(*) {BASE} AND rr.reason_retired = ANY(:ex)", p) > 0
    counted = mechanical_rates(engine, 2010, 2010).iloc[0]["mech"]
    assert counted == scalar(engine, f"SELECT COUNT(*) {BASE} AND {MECH}", p)


def test_ac8_top10_rate_reconciles(engine):
    df = mechanical_rates(engine, 2000, 2025).set_index("year")
    for year in (2000, 2014, 2025):
        p = {"year": year, "mech": MECHANICAL}
        top10 = scalar(engine, f"SELECT COUNT(*) {BASE} AND rr.grid_position_number <= 10", p)
        top10_mech = scalar(engine, f"SELECT COUNT(*) {BASE} AND rr.grid_position_number <= 10 AND {MECH}", p)
        assert (df.loc[year, "top10_starters"], df.loc[year, "top10_mech"]) == (top10, top10_mech)
        assert df.loc[year, "top10_rate"] == top10_mech / top10


def test_ac8_top10_rate_2025(engine):
    row = mechanical_rates(engine, 2025, 2025).iloc[0]
    assert (row.top10_mech, row.top10_starters, round(row.top10_rate, 3)) == (5, 240, 0.021)
