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

RACES_SQL = """
SELECT r.year, COUNT(DISTINCT rr.race_id) AS races
FROM race_result rr JOIN race r ON r.id = rr.race_id
WHERE r.year BETWEEN 1958 AND 2025
GROUP BY 1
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


def _read(engine, sql, params=None) -> pd.DataFrame:
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def load_slot_season(engine) -> pd.DataFrame:
    return _read(engine, SLOT_SEASON_SQL)


def load_races(engine) -> pd.DataFrame:
    return _read(engine, RACES_SQL)


def load_finish_grid(engine, first: int, last: int) -> pd.DataFrame:
    df = _read(engine, FINISH_GRID_SQL, {"first": first, "last": last})
    # Every slot x finish pair, so combinations that never happened show as 0, not a gap.
    full = pd.MultiIndex.from_product([range(1, 21), range(1, 23)], names=["slot", "finish"])
    df = df.set_index(["slot", "finish"]).reindex(full, fill_value=0).reset_index()
    df["share"] = df["n"] / df.groupby("slot")["n"].transform("sum")
    return df


def _in(df, first, last):
    return df[df["year"].between(first, last)]


def pole_win(slot_season, races, first, last) -> pd.DataFrame:
    """1a: one row per season, share of races won from grid slot 1."""
    wins = _in(slot_season, first, last).query("slot == 1")[["year", "wins"]]
    out = _in(races, first, last).merge(wins, on="year", how="left").fillna({"wins": 0})
    out["rate"] = out["wins"] / out["races"]
    return out.sort_values("year")


def by_slot(slot_season, first, last) -> pd.DataFrame:
    """1b: one row per grid slot 1-20."""
    d = _in(slot_season, first, last).query("1 <= slot <= 20")
    g = d.groupby("slot")[["starters", "finishers", "finish_sum", "wins", "podiums", "scorers"]].sum()
    g["avg_finish"] = g["finish_sum"] / g["finishers"]
    for col, name in [("wins", "win_rate"), ("podiums", "podium_rate"), ("scorers", "points_rate")]:
        g[name] = g[col] / g["starters"]
    return g.reset_index()


def back_of_grid(slot_season, first, last) -> pd.DataFrame:
    """1c: one row per season, starters from slot 11 or lower."""
    d = _in(slot_season, first, last).query("slot >= 11")
    g = d.groupby("year")[["starters", "scorers", "podiums"]].sum().reset_index()
    g["points_rate"] = g["scorers"] / g["starters"]
    g["podium_rate"] = g["podiums"] / g["starters"]
    return g
