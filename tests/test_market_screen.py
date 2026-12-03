"""Issue #18: the Market screen's top-3 share and chasing pack (AC-13, AC-15, AC-16).

The screen tests drive the real app and read what a viewer sees. The figures come from
metrics.top3_share and metrics.chasing_pack; test_top3_share.py and test_chasing_pack.py
reconcile them, counts included (1,753 of 2,640 points, 24 of 24 wins).
"""

from dashboard.metrics import read_sql
from tests.test_saturday_screen import open_app, tile

# Independent road: the championship table as it stood after 2025's last race,
# not the season table the screen reads.
OFFICIAL_2025 = """
SELECT c.name AS team, s.points
FROM race_constructor_standing s
JOIN constructor c ON c.id = s.constructor_id
WHERE s.race_id = (SELECT id FROM race WHERE year = 2025 ORDER BY round DESC LIMIT 1)
"""


def open_market():
    """The Market screen as it first opens."""
    at = open_app()
    # shortcut: AppTest.switch_page only opens file-based pages, and ours are functions,
    # so pick the page from the app's own menu through Streamlit-private attributes.
    pages = {p["page_name"]: page_hash for page_hash, p in at._registered_pages.items()}
    assert "Market" in pages, f"no Market screen in the menu, only {sorted(pages)}"
    at._page_hash = pages["Market"]
    at.run()
    assert not at.exception, at.exception
    assert [t.value for t in at.title] == ["Market"]
    return at


def chasing_table(at):
    """The 4b table: team, position, points, gap to 3rd."""
    tables = [d.value for d in at.dataframe if "Gap to 3rd" in d.value.columns]
    assert len(tables) == 1, f"expected one chasing-pack table, found {len(tables)}"
    return tables[0]


def test_ac13_market_screen(engine):  # engine: skips these tests when there are no secrets
    market = open_market()
    market.slider(key="market_seasons").set_value((2025, 2025)).run()
    assert not market.exception, market.exception
    assert tile(market, "Top-3 share of points") == "66.4%"
    assert tile(market, "Top-3 share of wins") == "100.0%"
    # 4a's headline states the same points share.
    assert any("top 3" in h.value and "66.4%" in h.value for h in market.subheader)


def test_ac15_market_screen(engine):
    market = open_market()
    table = chasing_table(market)
    assert len(table) == 7
    columns = ["Team", "Position", "Points", "Gap to 3rd"]
    assert table.iloc[0][columns].tolist() == ["Ferrari", 4, 398, 53]
    assert table.iloc[-1][columns].tolist() == ["Alpine", 10, 22, 429]
    # 4b's headline names the leader of the pack and its gap.
    assert any("Ferrari" in h.value and "53 points" in h.value for h in market.subheader)


def test_ac16_market_screen(engine):
    shown = chasing_table(open_market()).set_index("Team")["Points"].astype(float).to_dict()
    official = read_sql(engine, OFFICIAL_2025).set_index("team")["points"].astype(float).to_dict()
    assert shown["Ferrari"] == 398
    # Every team on screen carries its official points, and only the top 3 are left out.
    assert set(official) - set(shown) == {"McLaren", "Mercedes", "Red Bull"}
    assert shown == {team: official[team] for team in shown}
