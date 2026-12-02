"""Q1 sandbox data: two small queries, then pandas does the season filtering.

Definitions follow spec.md (starter, classified finisher, grid slot).
Sandbox only: lives on the q1-sandbox branch, not in dashboard/metrics.py.
"""

import pandas as pd
from sqlalchemy import text

STARTER = "rr.position_text NOT IN ('DNS', 'DNQ', 'DNP', 'EX')"

# One row per season x grid slot, all seasons the screen can show.
SLOT_SEASON_SQL = f"""
SELECT r.year, rr.grid_position_number AS slot,
       COUNT(*) AS starters,
       COUNT(rr.position_number) AS finishers,
       COALESCE(SUM(rr.position_number), 0) AS finish_sum,
       COUNT(*) FILTER (WHERE rr.position_number = 1) AS wins,
       COUNT(*) FILTER (WHERE rr.position_number <= 3) AS podiums,
       COUNT(*) FILTER (WHERE rr.points > 0) AS scorers
FROM race_result rr JOIN race r ON r.id = rr.race_id
WHERE {STARTER} AND rr.grid_position_number IS NOT NULL
  AND r.year BETWEEN 1958 AND 2025
GROUP BY 1, 2
"""

# Finish 21+ is grouped as 21; not classified (retired etc.) is 22 ("Out").
FINISH_GRID_SQL = f"""
SELECT rr.grid_position_number AS slot,
       CASE WHEN rr.position_number IS NULL THEN 22
            WHEN rr.position_number > 20 THEN 21
            ELSE rr.position_number END AS finish,
       COUNT(*) AS n
FROM race_result rr JOIN race r ON r.id = rr.race_id
WHERE {STARTER} AND rr.grid_position_number BETWEEN 1 AND 20
  AND r.year BETWEEN :first AND :last
GROUP BY 1, 2
"""


# 1a split by the race's track type; same pole-win definition as metrics.pole_win_rate.
POLE_BY_TYPE_SQL = """
SELECT r.circuit_type,
       COUNT(*) AS races,
       COUNT(*) FILTER (WHERE EXISTS (
           SELECT 1 FROM race_result x
           WHERE x.race_id = r.id AND x.grid_position_number = 1 AND x.position_number = 1
       )) AS wins
FROM race r
WHERE r.year BETWEEN :first AND :last
GROUP BY 1
"""


# Comeback finder: every scoring or podium finish from grid slot 2 or lower; pandas filters slot and result.
COMEBACKS_SQL = f"""
SELECT r.year, r.round, gp.full_name AS race, d.name AS driver, c.name AS team,
       rr.grid_position_number AS started, rr.position_number AS finished, rr.points
FROM race_result rr
JOIN race r ON r.id = rr.race_id
JOIN grand_prix gp ON gp.id = r.grand_prix_id
JOIN driver d ON d.id = rr.driver_id
JOIN constructor c ON c.id = rr.constructor_id
WHERE {STARTER} AND rr.grid_position_number >= 2
  AND (rr.points > 0 OR rr.position_number <= 3)
  AND r.year BETWEEN :first AND :last
"""


def _read(engine, sql, params=None) -> pd.DataFrame:
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def load_slot_season(engine) -> pd.DataFrame:
    return _read(engine, SLOT_SEASON_SQL)


def load_finish_grid(engine, first: int, last: int) -> pd.DataFrame:
    df = _read(engine, FINISH_GRID_SQL, {"first": first, "last": last})
    # Every slot x finish pair, so combinations that never happened show as 0, not a gap.
    full = pd.MultiIndex.from_product([range(1, 21), range(1, 23)], names=["slot", "finish"])
    df = df.set_index(["slot", "finish"]).reindex(full, fill_value=0).reset_index()
    df["share"] = df["n"] / df.groupby("slot")["n"].transform("sum")
    return df


def _in(df, first, last):
    return df[df["year"].between(first, last)]


def pole_win(engine, first, last) -> pd.DataFrame:
    """1a: the team's metrics.pole_win_rate (#6), renamed to the columns the pages use."""
    from dashboard.metrics import pole_win_rate
    return pole_win_rate(engine, first, last).rename(columns={"pole_wins": "wins", "pole_win_rate": "rate"})


def pole_win_by_type(engine, first, last) -> pd.DataFrame:
    """1a by track type: one row per circuit_type (STREET, ROAD, RACE)."""
    df = _read(engine, POLE_BY_TYPE_SQL, {"first": first, "last": last})
    return df.assign(rate=df["wins"] / df["races"])


def load_comebacks(engine, first, last) -> pd.DataFrame:
    return _read(engine, COMEBACKS_SQL, {"first": first, "last": last})


RESULTS = {"Win": "finished == 1", "Podium": "finished <= 3", "Points": "points > 0"}


def comebacks(cb, min_slot, result) -> pd.DataFrame:
    """Races where a car from min_slot or lower got `result` (Win/Podium/Points); biggest climbs first."""
    d = cb.query(f"started >= {int(min_slot)} and {RESULTS[result]}")
    return d.assign(gained=d["started"] - d["finished"]).sort_values(
        ["gained", "year", "round"], ascending=[False, False, False])


def by_slot(engine, slot_season, first, last) -> pd.DataFrame:
    """1b: the team's metrics.grid_slot_results (#7), one row per grid slot 1-20.

    The team's function has no points rate, so that one column still comes from slot_season.
    """
    from dashboard.metrics import grid_slot_results
    g = grid_slot_results(engine, first, last)
    scorers = _in(slot_season, first, last).query("1 <= slot <= 20").groupby("slot")["scorers"].sum()
    g = g.merge(scorers.rename("scorers"), left_on="slot", right_index=True, how="left")
    g["points_rate"] = g["scorers"] / g["starters"]
    return g


def back_of_grid(slot_season, first, last) -> pd.DataFrame:
    """1c: one row per season, starters from slot 11 or lower."""
    d = _in(slot_season, first, last).query("slot >= 11")
    g = d.groupby("year")[["starters", "scorers", "podiums"]].sum().reset_index()
    g["points_rate"] = g["scorers"] / g["starters"]
    g["podium_rate"] = g["podiums"] / g["starters"]
    return g
