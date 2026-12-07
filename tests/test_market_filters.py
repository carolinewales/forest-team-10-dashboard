"""Issue #22: the Market season slider and chasing-pack season picker (AC-19),
and AC-14, AC-15, AC-18 reached by moving them."""

from tests.test_market_screen import chasing_table, open_market, runs_table
from tests.test_pit_crew_screen import traces
from tests.test_saturday_screen import tile


def set_seasons(at, first, last):
    at.slider(key="market_seasons").set_value((first, last)).run()
    assert not at.exception, at.exception
    return at


def test_ac19_market_filter_defaults(engine):
    market = open_market()
    slider = market.slider(key="market_seasons")
    assert (slider.min, slider.max) == (1958, 2025)
    assert slider.value == (2000, 2025)
    assert market.selectbox(key="chasing_pack_season").value == 2025


def test_ac14_market_filtered(engine):
    market = set_seasons(open_market(), 2000, 2025)
    points = traces(market, "scatter")[0]  # 4a: the points-share line comes first, the wins-share line second
    share = dict(zip(points["x"], points["y"]))
    assert len(share) == 26
    low, high = min(share, key=share.get), max(share, key=share.get)
    assert (low, round(share[low] * 100, 1)) == (2012, 61.3)
    assert (high, round(share[high] * 100, 1)) == (2002, 85.5)


def test_ac15_chasing_pack_picker(engine):
    market = open_market()
    market.selectbox(key="chasing_pack_season").set_value(2024).run()
    assert not market.exception, market.exception
    assert chasing_table(market).iloc[0]["Team"] == "Mercedes"  # the picker moves the pack: 4th in 2024
    market.selectbox(key="chasing_pack_season").set_value(2025).run()
    set_seasons(market, 2010, 2015)  # the Seasons slider does not move the chasing pack
    table = chasing_table(market)
    columns = ["Team", "Position", "Points", "Gap to 3rd"]
    assert len(table) == 7
    assert table.iloc[0][columns].tolist() == ["Ferrari", 4, 398, 53]
    assert table.iloc[-1][columns].tolist() == ["Alpine", 10, 22, 429]


def test_ac18_market_filtered(engine):
    market = set_seasons(open_market(), 2025, 2025)
    set_seasons(market, 2000, 2025)
    assert float(tile(market, "Median top-3 run").split()[0]) == 4
    assert float(tile(market, "Longest top-3 run").split()[0]) == 15
    assert len(runs_table(market)) == 19
