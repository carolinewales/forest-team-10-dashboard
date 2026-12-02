"""Race day (Q2, Q3) and Market (Q4) sandbox data, following spec.md's definitions.

Sandbox only: lives on the q1-sandbox branch, not in dashboard/metrics.py.
"""

import pandas as pd
from sqlalchemy import text

STARTER = "rr.position_text NOT IN ('DNS', 'DNQ', 'DNP', 'EX')"

# spec.md "Mechanical failure": a car part failed. Crashes, punctures, wheel nuts, out of fuel etc. are not.
MECHANICAL = [
    "Engine", "Gearbox", "Hydraulics", "Brakes", "Suspension", "Electrical", "Power unit", "Transmission",
    "Driveshaft", "Driveshaft hub", "Halfshaft", "Drivetrain", "Differential", "Clutch", "Oil leak",
    "Oil pressure", "Oil line", "Fuel pressure", "Fuel system", "Fuel pump", "Fuel leak", "Fuel cell", "Fuel",
    "Overheating", "Cooling system", "Coolant leak", "Radiator", "Water leak", "Water pressure", "Exhaust",
    "Power loss", "Steering", "Power steering", "Track rod", "Throttle", "Turbo", "Turbocharger", "Mechanical",
    "Mechenical", "Rear wing", "Front wing", "Broken wing", "Undertray", "Broken floor", "Chassis", "Alternator",
    "Battery", "Electronics", "Ignition", "Spark plugs", "Vibrations", "Fire", "Fire extinguisher", "Handling",
    "Pneumatics", "Technical defect", "Brake bias", "Launch control", "Traction control", "Crankshaft",
    "Hybrid system", "Energy storage system failure", "KERS failure", "Airbox", "Wheel bearing", "Wheel hub",
]

RELIABILITY_SQL = f"""
SELECT r.year,
       COUNT(*) AS starters,
       COUNT(*) FILTER (WHERE rr.reason_retired = ANY(:mech)) AS mech,
       COUNT(*) FILTER (WHERE rr.grid_position_number <= 10) AS top10,
       COUNT(*) FILTER (WHERE rr.grid_position_number <= 10 AND rr.reason_retired = ANY(:mech)) AS top10_mech
FROM race_result rr JOIN race r ON r.id = rr.race_id
WHERE {STARTER} AND r.year BETWEEN 1994 AND 2025
GROUP BY 1 ORDER BY 1
"""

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

STANDINGS_SQL = """
SELECT s.year, s.position_number AS position, s.constructor_id, k.name AS team, s.points
FROM season_constructor_standing s JOIN constructor k ON k.id = s.constructor_id
WHERE s.year BETWEEN 1958 AND 2025
"""

WINS_SQL = """
SELECT r.year, rr.constructor_id, COUNT(*) AS wins
FROM race_result rr JOIN race r ON r.id = rr.race_id
WHERE rr.position_number = 1 AND r.year BETWEEN 1958 AND 2025
GROUP BY 1, 2
"""


def _read(engine, sql, params=None) -> pd.DataFrame:
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def _in(df, first, last):
    return df[df["year"].between(first, last)]


# ---- Q2 reliability ------------------------------------------------------------
def load_reliability(engine) -> pd.DataFrame:
    df = _read(engine, RELIABILITY_SQL, {"mech": MECHANICAL})
    df["mech_rate"] = df["mech"] / df["starters"]
    df["top10_rate"] = df["top10_mech"] / df["top10"]
    return df


def load_causes(engine, first, last) -> pd.DataFrame:
    return _read(engine, CAUSES_SQL, {"mech": MECHANICAL, "first": first, "last": last})


# ---- Q3 pit crew ---------------------------------------------------------------
def load_team_stops(engine) -> pd.DataFrame:
    return _read(engine, TEAM_STOPS_SQL)


def load_places(engine) -> pd.DataFrame:
    return _read(engine, PLACES_SQL)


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
    return _read(engine, STANDINGS_SQL)


def load_wins(engine) -> pd.DataFrame:
    return _read(engine, WINS_SQL)


def top3_share(standings, wins, first, last) -> pd.DataFrame:
    """4a: per season, top-3 teams' share of all points and of all race wins."""
    s = _in(standings, first, last)
    pts = s.assign(top=s.position <= 3).groupby("year").apply(
        lambda g: pd.Series({"top_points": g.loc[g.top, "points"].sum(), "points": g.points.sum()}),
        include_groups=False)
    top_ids = s[s.position <= 3][["year", "constructor_id"]].drop_duplicates().assign(top=True)
    w = _in(wins, first, last).merge(top_ids, on=["year", "constructor_id"], how="left").fillna({"top": False})
    win = w.groupby("year").apply(
        lambda g: pd.Series({"top_wins": g.loc[g.top.astype(bool), "wins"].sum(), "wins": g.wins.sum()}),
        include_groups=False)
    out = pts.join(win).reset_index()
    out["points_share"] = out.top_points / out.points
    out["wins_share"] = out.top_wins / out.wins
    return out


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
