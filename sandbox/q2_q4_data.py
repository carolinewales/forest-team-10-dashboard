"""Race day (Q2, Q3) and Market (Q4) sandbox data, following spec.md's definitions.

Sandbox only: lives on the q1-sandbox branch. 2a/2b (#9) and 4a (#12) now come from the team's
dashboard/metrics.py; the rest are still sandbox queries.
"""

import pandas as pd

from dashboard import metrics as m

STARTER = "rr.position_text NOT IN ('DNS', 'DNQ', 'DNP', 'EX')"

# spec.md "Mechanical failure": the team's list, so every screen counts the same retirements.
MECHANICAL = m.MECHANICAL

CAUSES_SQL = f"""
SELECT rr.reason_retired AS cause, COUNT(*) AS n
FROM race_result rr JOIN race r ON r.id = rr.race_id
WHERE {STARTER} AND rr.reason_retired = ANY(:mech) AND r.year BETWEEN :first AND :last
GROUP BY 1 ORDER BY 2 DESC
"""

# A counted stop is at most twice its race's median stop time (spec.md).
COUNTED = """
WITH med AS (
  SELECT race_id, PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY time_millis) AS med
  FROM pit_stop WHERE time_millis IS NOT NULL GROUP BY race_id
), counted AS (
  SELECT ps.*, r.year, med.med
  FROM pit_stop ps JOIN med USING (race_id) JOIN race r ON r.id = ps.race_id
  WHERE ps.time_millis <= 2 * med.med AND r.year BETWEEN 1994 AND 2025
)
"""

TEAM_STOPS_SQL = COUNTED + """
, pos AS (
  SELECT year, constructor_id, MIN(position_number) AS position
  FROM season_constructor_standing GROUP BY 1, 2
)
SELECT c.year, k.name AS team, c.constructor_id,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY c.time_millis) / 1000.0 AS median_stop,
       COUNT(*) AS stops, pos.position
FROM counted c
JOIN constructor k ON k.id = c.constructor_id
LEFT JOIN pos ON pos.year = c.year AND pos.constructor_id = c.constructor_id
GROUP BY 1, 2, 3, pos.position
"""

PLACES_SQL = COUNTED + f"""
, driver_race AS (
  SELECT race_id, driver_id, year, AVG(time_millis) AS mean_stop, MAX(med) AS med
  FROM counted GROUP BY 1, 2, 3
)
SELECT d.year,
       CASE WHEN d.mean_stop < d.med THEN 'Faster' ELSE 'Slower' END AS grp,
       COUNT(*) AS n,
       SUM(rr.grid_position_number - rr.position_number) AS gained
FROM driver_race d
JOIN race_result rr ON rr.race_id = d.race_id AND rr.driver_id = d.driver_id
WHERE {STARTER} AND rr.position_number IS NOT NULL AND rr.grid_position_number IS NOT NULL
GROUP BY 1, 2
"""




def _in(df, first, last):
    return df[df["year"].between(first, last)]


# ---- Q2 reliability ------------------------------------------------------------
def load_reliability(engine) -> pd.DataFrame:
    """2a/2b: the team's metrics.mechanical_rates (#9), renamed to the columns the pages use."""
    return m.mechanical_rates(engine, 1994, 2025).rename(columns={"top10_starters": "top10"})


def load_causes(engine, first, last) -> pd.DataFrame:
    return m.read_sql(engine, CAUSES_SQL, {"mech": MECHANICAL, "first": first, "last": last})


# ---- Q3 pit crew ---------------------------------------------------------------
def load_team_stops(engine) -> pd.DataFrame:
    return m.read_sql(engine, TEAM_STOPS_SQL)


def pit_wall_summary(team_stops, first, last) -> pd.Series:
    """3a takeaway: seasons where the champion had a top-3 crew, and the average finish of each half of the crews."""
    d = _in(team_stops.dropna(subset=["position"]), first, last).copy()
    d["speed_rank"] = d.groupby("year").median_stop.rank(method="min")
    fast = d.speed_rank <= d.groupby("year").team.transform("size") / 2
    champ = d[d.position == 1]
    return pd.Series({"seasons": len(champ), "champ_top3": int((champ.speed_rank <= 3).sum()),
                      "fast_pos": d[fast].position.mean(), "slow_pos": d[~fast].position.mean()})


def load_places(engine) -> pd.DataFrame:
    return m.read_sql(engine, PLACES_SQL)


def places_summary(places, first, last) -> pd.DataFrame:
    """3b: one row per group (Faster, Slower) over the chosen seasons."""
    g = _in(places, first, last).groupby("grp")[["n", "gained"]].sum()
    g["avg_gained"] = g["gained"] / g["n"]
    return g.reset_index()


def places_by_season(places, first, last) -> pd.DataFrame:
    """3b by season: faster group's average gain minus slower group's."""
    d = _in(places, first, last).assign(avg=lambda x: x.gained / x.n)
    w = d.pivot(index="year", columns="grp", values="avg").dropna()
    return w.assign(edge=w["Faster"] - w["Slower"]).reset_index()


# ---- Q4 market -----------------------------------------------------------------
def load_standings(engine) -> pd.DataFrame:
    """Official constructors' standings, every season: the team's metrics.team_season_points."""
    return m.team_season_points(engine, 1958, 2025)


def top3_share(engine, first, last) -> pd.DataFrame:
    """4a: the team's metrics.top3_share (#12), renamed to the columns the pages use."""
    return m.top3_share(engine, first, last).rename(columns={
        "top3_points": "top_points", "all_points": "points", "top3_wins": "top_wins", "all_wins": "wins",
        "top3_points_share": "points_share", "top3_win_share": "wins_share"})


def chasing_pack(standings, season) -> pd.DataFrame:
    """4b: teams 4th or lower in one season, with their gap to 3rd."""
    s = standings[standings.year == season].sort_values("position")
    third = s.loc[s.position == 3, "points"].iloc[0]
    pack = s[s.position >= 4].copy()
    pack["gap"] = third - pack["points"]
    return pack


def top3_runs(standings) -> pd.DataFrame:
    """4c: unbroken runs of seasons in the top 3, over the full history."""
    t = (standings[standings.position <= 3][["constructor_id", "team", "year"]]
         .drop_duplicates().sort_values(["constructor_id", "year"]))
    t["run"] = (t.groupby("constructor_id")["year"].diff() != 1).cumsum()
    runs = t.groupby("run").agg(team=("team", "first"), first=("year", "min"), last=("year", "max"))
    runs["length"] = runs["last"] - runs["first"] + 1
    runs["ongoing"] = runs["last"] == 2025
    return runs.reset_index(drop=True)


def runs_overlapping(runs, first, last) -> pd.DataFrame:
    return runs[(runs["last"] >= first) & (runs["first"] <= last)]
