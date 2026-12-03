"""The Market screen: top-3 share and chasing pack (Issue #18: AC-13, AC-15, AC-16, AC-20),
and top-3 runs (Issue #19: AC-17, AC-18).

The screen tests drive the real app and read what a viewer sees. The figures come from
metrics.top3_share and metrics.chasing_pack; test_top3_share.py and test_chasing_pack.py
reconcile them, counts included (1,753 of 2,640 points, 24 of 24 wins).
The runs come from metrics.top3_runs and metrics.top3_run_summary, reconciled in test_top3_runs.py.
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


NOTE_2007 = ("2007: McLaren won 8 of 17 races but was excluded from the championship, "
             "so its wins are not in the top-3 share.")

# The note's own numbers, counted from the race results.
MCLAREN_2007 = """
SELECT COUNT(*) FILTER (WHERE x.constructor_id = 'mclaren') AS mclaren_wins, COUNT(*) AS races
FROM race_result x
JOIN race r ON r.id = x.race_id
WHERE r.year = 2007 AND x.position_number = 1
"""


def test_ac20_market_screen(engine):
    assert read_sql(engine, MCLAREN_2007).iloc[0].tolist() == [8, 17]
    market = open_market()
    shown = {}
    for seasons in [(2000, 2025), (2007, 2007), (2000, 2006), (2008, 2025)]:
        market.slider(key="market_seasons").set_value(seasons).run()
        assert not market.exception, market.exception
        shown[seasons] = NOTE_2007 in [c.value for c in market.caption]
    assert shown == {(2000, 2025): True, (2007, 2007): True, (2000, 2006): False, (2008, 2025): False}


def market_2000_2025():
    """The Market screen with the seasons set to 2000-2025, whatever the slider's default is."""
    market = open_market()
    market.slider(key="market_seasons").set_value((2000, 2025)).run()
    assert not market.exception, market.exception
    return market


def runs_table(at):
    """The 4c table: team, first season, last season, length."""
    columns = {"Team", "First season", "Last season", "Length"}
    tables = [d.value for d in at.dataframe if columns <= set(d.value.columns)]
    assert len(tables) == 1, f"expected one top-3 runs table, found {len(tables)}"
    return tables[0]


def run_row(table, team, first_season):
    rows = table[(table["Team"] == team) & (table["First season"].astype(str) == str(first_season))]
    assert len(rows) == 1, f"expected one {team} run from {first_season}, found {len(rows)}"
    return rows.iloc[0]


def marked_ongoing(row):
    """The row says "ongoing" in words; which column says it is the screen's choice."""
    return any("ongoing" in str(cell).lower() for cell in row)


def test_ac17_market_screen(engine):
    market = market_2000_2025()
    table = runs_table(market)

    ferrari = run_row(table, "Ferrari", 1994)  # starts before 2000: the earlier seasons count
    assert str(ferrari["Last season"]) == "2008"
    assert int(ferrari["Length"]) == 15
    assert not marked_ongoing(ferrari)

    red_bull = run_row(table, "Red Bull", 2016)
    assert str(red_bull["Last season"]).startswith("2025")
    assert marked_ongoing(red_bull)

    # 4c's headline names the longest run and the one still going.
    assert any("Ferrari" in h.value and "15" in h.value and "Red Bull" in h.value for h in market.subheader)


def test_ac18_market_screen(engine):
    market = market_2000_2025()
    labels = [m.label for m in market.metric]
    assert {"Median top-3 run", "Longest top-3 run"} <= set(labels), f"run tiles missing, only {labels}"
    # The number leads the tile; a unit may follow it ("4 seasons").
    assert float(tile(market, "Median top-3 run").split()[0]) == 4
    assert float(tile(market, "Longest top-3 run").split()[0]) == 15
    # The tiles summarise the 19 runs listed in the table.
    assert len(runs_table(market)) == 19


def test_ac17_ac18_follow_the_slider(engine):
    """4c's headline reads correctly in its special cases, and the run tiles move with the seasons."""
    market = open_market()
    headlines, tiles = {}, {}
    for seasons in [(1980, 1990), (2025, 2025), (1980, 1981)]:
        market.slider(key="market_seasons").set_value(seasons).run()
        assert not market.exception, market.exception
        headlines[seasons] = [h.value for h in market.subheader if "longest" in h.value]
        tiles[seasons] = (tile(market, "Median top-3 run"), tile(market, "Longest top-3 run"))
    assert headlines == {
        # No run in the range is ongoing: only the longest is named.
        (1980, 1990): ["McLaren's 10-season run is the longest"],
        # The longest run is itself ongoing: the team is named once.
        (2025, 2025): ["Red Bull's 10-season run is the longest and is still going"],
        # Williams 1979-1981 and Renault 1981-1983 tie: neither is called the only longest.
        (1980, 1981): ["Williams and Renault tie for the longest run, at 3 seasons each"],
    }
    assert tiles[(1980, 1990)] == ("2 seasons", "10 seasons")
