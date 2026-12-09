"""The data layer: one function for each figure the dashboard shows.

Each function takes the database engine and returns a small DataFrame. The
heavy work (joining, filtering, adding up) happens in SQL on the server, so
only the finished numbers travel to the app. Queries on the course server
stop after 30 seconds; aggregating in SQL keeps them well under that.

The screens in streamlit_app.py call these functions; the tests in tests/
call the same functions and check their answers against the database.

Add one function here for each figure your spec defines.
"""

import pandas as pd
import sqlalchemy
from sqlalchemy import text


def read_sql(engine: sqlalchemy.Engine, sql: str, params: dict | None = None) -> pd.DataFrame:
    """Run one read-only query and hand back the rows.

    Values from filters go in `params` (written `:name` in the SQL), never
    pasted into the SQL text.
    """
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def about(engine: sqlalchemy.Engine) -> pd.DataFrame:
    """What this database is, in one row. Every course database has it."""
    return read_sql(engine, "SELECT display_name, description, granularity FROM meta.about")


def pole_win_rate(engine: sqlalchemy.Engine, start_year: int, end_year: int) -> pd.DataFrame:
    """Share of races won from pole position (grid slot 1), one row per season.

    Columns: year, races, pole_wins, pole_win_rate (a fraction, 0 to 1).
    Seasons run from start_year to end_year, both included.
    """
    return read_sql(
        engine,
        """
        SELECT r.year,
               COUNT(*) AS races,
               COUNT(*) FILTER (WHERE EXISTS (
                   SELECT 1 FROM race_result x
                   WHERE x.race_id = r.id AND x.grid_position_number = 1 AND x.position_number = 1
               )) AS pole_wins
        FROM race r
        WHERE r.year BETWEEN :a AND :b
        GROUP BY r.year
        ORDER BY r.year
        """,
        {"a": start_year, "b": end_year},
    ).assign(pole_win_rate=lambda d: d["pole_wins"] / d["races"])


# spec.md "Mechanical failure": reason_retired values meaning a car part failed. Crashes, illness,
# rule breaches, withdrawals and the grey zone (punctures, tyres, wheel nuts, out of fuel) are not.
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


def mechanical_rates(engine: sqlalchemy.Engine, first: int, last: int) -> pd.DataFrame:
    """Questions 2a and 2b: share of starters retiring with a mechanical failure, by season.

    One row per season: starters, mechanical retirements and their rate (2a), and the
    same for starters from grid slots 1-10 (2b). Starters exclude DNS, DNQ, DNP and EX.
    """
    df = read_sql(engine, """
        SELECT r.year,
               COUNT(*) AS starters,
               COUNT(*) FILTER (WHERE rr.reason_retired = ANY(:mech)) AS mech,
               COUNT(*) FILTER (WHERE rr.grid_position_number <= 10) AS top10_starters,
               COUNT(*) FILTER (WHERE rr.grid_position_number <= 10
                                  AND rr.reason_retired = ANY(:mech)) AS top10_mech
        FROM race_result rr JOIN race r ON r.id = rr.race_id
        WHERE rr.position_text NOT IN ('DNS', 'DNQ', 'DNP', 'EX')
          AND r.year BETWEEN :first AND :last
        GROUP BY 1 ORDER BY 1
    """, {"mech": MECHANICAL, "first": first, "last": last})
    df["mech_rate"] = df["mech"] / df["starters"]
    df["top10_rate"] = df["top10_mech"] / df["top10_starters"]
    return df


def grid_slot_results(engine: sqlalchemy.Engine, first: int, last: int) -> pd.DataFrame:
    """Question 1b: how each starting grid slot (1-20) finishes, wins and reaches the podium.

    One row per slot: starters, average finish (classified finishers only),
    wins and win rate, podiums and podium rate, over seasons first..last.
    Starters exclude DNS, DNQ, DNP and EX; pit-lane starts (no grid slot) are left out.
    """
    df = read_sql(engine, """
        SELECT rr.grid_position_number AS slot,
               COUNT(*) AS starters,
               AVG(rr.position_number) AS avg_finish,
               COUNT(*) FILTER (WHERE rr.position_number = 1) AS wins,
               COUNT(*) FILTER (WHERE rr.position_number <= 3) AS podiums
        FROM race_result rr JOIN race r ON r.id = rr.race_id
        WHERE rr.position_text NOT IN ('DNS', 'DNQ', 'DNP', 'EX')
          AND rr.grid_position_number BETWEEN 1 AND 20
          AND r.year BETWEEN :first AND :last
        GROUP BY 1 ORDER BY 1
    """, {"first": first, "last": last})
    df["avg_finish"] = df["avg_finish"].astype(float)
    df["win_rate"] = df["wins"] / df["starters"]
    df["podium_rate"] = df["podiums"] / df["starters"]
    return df


def grid_finish_probabilities(engine: sqlalchemy.Engine, first: int, last: int) -> pd.DataFrame:
    """Question 1b grid: chance that a car starting in slot s finishes in slot f (both 1-20).

    One row per (start_slot, finish_slot), 400 rows: probability = finishes in that slot
    divided by all starters from that start slot, so cell (1, 1) is slot 1's win rate.
    Same starters as grid_slot_results; non-finishers count in the denominator only.
    """
    return read_sql(engine, """
        WITH s AS (
            SELECT rr.grid_position_number AS start_slot, rr.position_number AS finish
            FROM race_result rr JOIN race r ON r.id = rr.race_id
            WHERE rr.position_text NOT IN ('DNS', 'DNQ', 'DNP', 'EX')
              AND rr.grid_position_number BETWEEN 1 AND 20
              AND r.year BETWEEN :first AND :last
        )
        SELECT a.start_slot, f.finish_slot,
               COUNT(*) FILTER (WHERE s.finish = f.finish_slot)::float / COUNT(*) AS probability
        FROM generate_series(1, 20) AS a(start_slot)
        CROSS JOIN generate_series(1, 20) AS f(finish_slot)
        JOIN s ON s.start_slot = a.start_slot
        GROUP BY 1, 2 ORDER BY 1, 2
    """, {"first": first, "last": last})


def back_of_grid_rates(engine: sqlalchemy.Engine, first: int, last: int) -> pd.DataFrame:
    """Question 1c: share of cars starting 11th or lower that score points or reach the podium.

    One row per season first..last: starters (grid slot 11 or lower), points_finishes,
    points_rate, podiums, podium_rate. Starters exclude DNS, DNQ, DNP and EX.
    """
    df = read_sql(engine, """
        SELECT r.year,
               COUNT(*) AS starters,
               COUNT(*) FILTER (WHERE rr.points > 0) AS points_finishes,
               COUNT(*) FILTER (WHERE rr.position_number <= 3) AS podiums
        FROM race_result rr JOIN race r ON r.id = rr.race_id
        WHERE rr.position_text NOT IN ('DNS', 'DNQ', 'DNP', 'EX')
          AND rr.grid_position_number >= 11
          AND r.year BETWEEN :first AND :last
        GROUP BY 1 ORDER BY 1
    """, {"first": first, "last": last})
    df["points_rate"] = df["points_finishes"] / df["starters"]
    df["podium_rate"] = df["podiums"] / df["starters"]
    return df


def top3_share(engine: sqlalchemy.Engine, start_year: int, end_year: int) -> pd.DataFrame:
    """Share of all points and of all race wins taken by the top 3 teams, one row per season.

    Top 3 means positions 1-3 in the official constructors' championship.
    Columns: year, top3_points, all_points, top3_points_share, top3_wins,
    all_wins, top3_win_share (shares are fractions, 0 to 1).
    Seasons run from start_year to end_year, both included (1958 on).
    """
    return read_sql(
        engine,
        """
        WITH points AS (
            SELECT year,
                   SUM(points) FILTER (WHERE position_number <= 3) AS top3_points,
                   SUM(points) AS all_points
            FROM season_constructor_standing
            WHERE year BETWEEN :a AND :b
            GROUP BY year
        ), wins AS (
            -- EXISTS counts each win once, even when a team has several standings rows
            -- A team excluded from the championship (McLaren 2007) has no position,
            -- so its wins count in all_wins but not in top3_wins
            SELECT r.year,
                   COUNT(*) FILTER (WHERE EXISTS (
                       SELECT 1 FROM season_constructor_standing s
                       WHERE s.year = r.year AND s.constructor_id = x.constructor_id
                         AND s.position_number <= 3
                   )) AS top3_wins,
                   COUNT(*) AS all_wins
            FROM race_result x
            JOIN race r ON r.id = x.race_id
            WHERE x.position_number = 1 AND r.year BETWEEN :a AND :b
            GROUP BY r.year
        )
        SELECT p.year, p.top3_points, p.all_points, w.top3_wins, w.all_wins
        FROM points p
        JOIN wins w ON w.year = p.year
        ORDER BY p.year
        """,
        {"a": start_year, "b": end_year},
    ).assign(
        top3_points_share=lambda d: d["top3_points"] / d["all_points"],
        top3_win_share=lambda d: d["top3_wins"] / d["all_wins"],
    )


def team_season_points(engine: sqlalchemy.Engine, start_year: int, end_year: int) -> pd.DataFrame:
    """Official championship points and position, one row per published standings row.

    Columns: year, constructor_id, team (display name), position, points.
    Position is empty for a team excluded from the championship. Before 1986
    a team can have several rows in a season, one per engine supplier.
    Seasons run from start_year to end_year, both included (1958 on).
    """
    return read_sql(
        engine,
        """
        SELECT s.year, s.constructor_id, c.name AS team, s.position_number AS position, s.points
        FROM season_constructor_standing s
        JOIN constructor c ON c.id = s.constructor_id
        WHERE s.year BETWEEN :a AND :b
        ORDER BY s.year, s.position_display_order
        """,
        {"a": start_year, "b": end_year},
    )


def team_pit_stops(engine: sqlalchemy.Engine, first: int, last: int) -> pd.DataFrame:
    """Each team's median pit-stop time and final championship position, one row per team per season.

    Only counted stops are used: a stop longer than twice its race's median
    stop time is left out (spec.md, "Counted pit stop").
    Columns: year, constructor_id, team (display name), stops (counted stops),
    median_stop (seconds), position (final championship position, empty for a
    team excluded from the championship).
    Seasons run from first to last, both included (1994 on).
    """
    df = read_sql(
        engine,
        """
        WITH stops AS (
            SELECT r.year, p.race_id, p.constructor_id, p.time_millis
            FROM pit_stop p JOIN race r ON r.id = p.race_id
            WHERE r.year BETWEEN :a AND :b
        ),
        race_median AS (
            SELECT race_id, PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY time_millis) AS med
            FROM stops GROUP BY race_id
        ),
        counted AS (
            SELECT s.* FROM stops s JOIN race_median m USING (race_id)
            WHERE s.time_millis <= 2 * m.med
        )
        SELECT c.year, c.constructor_id, k.name AS team, COUNT(*) AS stops,
               PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY c.time_millis) / 1000 AS median_stop,
               MIN(s.position_number) AS position
        FROM counted c
        JOIN constructor k ON k.id = c.constructor_id
        LEFT JOIN season_constructor_standing s ON s.year = c.year AND s.constructor_id = c.constructor_id
        GROUP BY c.year, c.constructor_id, k.name
        ORDER BY c.year, position, team
        """,
        {"a": first, "b": last},
    )
    # Rounded here, not in SQL: Postgres and Python break a half-millisecond tie in opposite directions.
    df["median_stop"] = df["median_stop"].round(3)
    return df


def places_gained_by_stop_speed(engine: sqlalchemy.Engine, first: int, last: int) -> pd.DataFrame:
    """Average places gained, grid to finish, by drivers whose stops were faster or slower than their race's median.

    A driver is "faster" in a race when the mean of their counted stops is below
    that race's median stop time, otherwise "slower" (spec.md, "Stop speed vs.
    race"). Only classified finishers with a grid slot count; a stop longer than
    twice its race's median is left out (spec.md, "Counted pit stop").
    Columns: year (empty on the two overall rows for the whole range), group
    ("faster" or "slower"), driver_races, places_gained (mean grid minus finish).
    Seasons run from first to last, both included (1994 on).
    """
    return read_sql(
        engine,
        """
        WITH stops AS (
            SELECT r.year, p.race_id, p.driver_id, p.time_millis
            FROM pit_stop p JOIN race r ON r.id = p.race_id
            WHERE r.year BETWEEN :a AND :b
        ),
        race_median AS (
            SELECT race_id, PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY time_millis) AS med
            FROM stops GROUP BY race_id
        ),
        drivers AS (
            SELECT s.year, s.race_id, s.driver_id,
                   CASE WHEN AVG(s.time_millis) < MIN(m.med) THEN 'faster' ELSE 'slower' END AS grp
            FROM stops s JOIN race_median m USING (race_id)
            WHERE s.time_millis <= 2 * m.med
            GROUP BY s.year, s.race_id, s.driver_id
        )
        SELECT d.year, d.grp AS "group", COUNT(*) AS driver_races,
               AVG(rr.grid_position_number - rr.position_number)::float AS places_gained
        FROM drivers d
        JOIN race_result rr ON rr.race_id = d.race_id AND rr.driver_id = d.driver_id
        WHERE rr.position_number IS NOT NULL AND rr.grid_position_number > 0
        GROUP BY GROUPING SETS ((d.year, d.grp), (d.grp))
        ORDER BY d.year NULLS LAST, d.grp
        """,
        {"a": first, "b": last},
    )


def chasing_pack(engine: sqlalchemy.Engine, season: int) -> pd.DataFrame:
    """Teams that finished 4th or lower in one season and how many points they were behind 3rd.

    Points are the official standings figures, never recomputed (spec.md, "Points").
    Columns: constructor_id, team (display name), position, points, gap (3rd's points minus the team's),
    also_top3 (the same team also finished in the top 3, with another engine maker).
    One row per standings entry: some older seasons list a team once per engine maker.
    Teams excluded from the championship (no position) are left out.
    """
    return read_sql(
        engine,
        """
        SELECT s.constructor_id, c.name AS team, s.position_number AS position, s.points,
               t.points - s.points AS gap,
               EXISTS (
                   SELECT 1 FROM season_constructor_standing b
                   WHERE b.year = s.year AND b.constructor_id = s.constructor_id
                     AND b.position_number <= 3
               ) AS also_top3
        FROM season_constructor_standing s
        JOIN constructor c ON c.id = s.constructor_id
        JOIN season_constructor_standing t ON t.year = s.year AND t.position_number = 3
        WHERE s.year = :y AND s.position_number >= 4
        ORDER BY s.position_number, s.position_display_order
        """,
        {"y": season},
    )


def season_place_value(engine: sqlalchemy.Engine, season: int) -> pd.DataFrame:
    """What one place is worth in one season: races held, and midfield points per place.

    Points per place = (average points for finishing 6th minus for 11th) / 5, the five places
    around the points line where the chasing pack races. One row; columns: races, points_per_place.
    """
    return read_sql(
        engine,
        """
        SELECT (SELECT COUNT(*) FROM race WHERE year = :y) AS races,
               ((AVG(CASE WHEN rr.position_number = 6 THEN COALESCE(rr.points, 0) END)
                 - AVG(CASE WHEN rr.position_number = 11 THEN COALESCE(rr.points, 0) END)) / 5.0)::float
                   AS points_per_place
        FROM race_result rr JOIN race r ON r.id = rr.race_id
        WHERE r.year = :y
        """,
        {"y": season},
    )


def chasing_pack_gaps(engine: sqlalchemy.Engine, first: int, last: int) -> pd.DataFrame:
    """Points between each chasing-pack team (4th or lower) and the team one place ahead, per season.

    Official standings figures. Columns: year, gap. Seasons first to last, both included.
    """
    return read_sql(
        engine,
        """
        SELECT year, gap FROM (
            SELECT year, LAG(points) OVER (PARTITION BY year ORDER BY position_number, position_display_order)
                         - points AS gap
            FROM season_constructor_standing
            WHERE year BETWEEN :a AND :b AND position_number >= 4
        ) g
        WHERE gap IS NOT NULL
        ORDER BY year
        """,
        {"a": first, "b": last},
    )


def team_race_profile(engine: sqlalchemy.Engine, season: int) -> pd.DataFrame:
    """Each team's Saturday and Sunday in one season: where its cars started and finished, and how often they broke.

    For the Market page's "which package each chasing team needs". Starters exclude DNS, DNQ, DNP and EX
    (as in mechanical_rates); places gained is grid minus finish over classified finishers with a grid slot
    (as in places_gained_by_stop_speed); mechanical uses MECHANICAL.
    Columns: constructor_id, starters, avg_grid, avg_finish (classified finishers), places_gained, mech, mech_rate.
    """
    df = read_sql(engine, """
        SELECT rr.constructor_id,
               COUNT(*) AS starters,
               AVG(rr.grid_position_number) FILTER (WHERE rr.grid_position_number > 0)::float AS avg_grid,
               AVG(rr.position_number)::float AS avg_finish,
               AVG(rr.grid_position_number - rr.position_number)
                   FILTER (WHERE rr.position_number IS NOT NULL AND rr.grid_position_number > 0)::float
                   AS places_gained,
               COUNT(*) FILTER (WHERE rr.reason_retired = ANY(:mech)) AS mech
        FROM race_result rr JOIN race r ON r.id = rr.race_id
        WHERE rr.position_text NOT IN ('DNS', 'DNQ', 'DNP', 'EX') AND r.year = :y
        GROUP BY 1
    """, {"mech": MECHANICAL, "y": season})
    df["mech_rate"] = df["mech"] / df["starters"]
    return df


def package_fit(profile: pd.DataFrame, stops: pd.DataFrame) -> tuple[pd.DataFrame, float, float]:
    """Which package each team's season points to, by a stated rule (the call stays Anne's).

    Qualifying: the team's cars gained places in races on average, so their Sunday beats their Saturday and
    starting position holds them back. Race day: the team broke down more often than the field. Pit stop time
    is shown but does not decide: teams' median stops differ by fractions of a second, worth little on Sunday.
    Returns the profile with median_stop (team_pit_stops; none before 1994), qualifying and race_day added,
    the field's mechanical rate, and the typical team's median stop in seconds (NaN without pit stop data).
    """
    df = profile.merge(stops[["constructor_id", "median_stop"]], on="constructor_id", how="left")
    field_mech = df["mech"].sum() / df["starters"].sum()
    field_stop = stops["median_stop"].median()
    df["qualifying"] = df["places_gained"] > 0
    df["race_day"] = df["mech_rate"] > field_mech
    return df, field_mech, field_stop


# The spec's history ends here: the database also holds a later season (2026), left out on purpose.
HISTORY_LAST_SEASON = 2025

TOP3_RUNS_SQL = """
    WITH top3 AS (
        SELECT constructor_id, year,
               year - ROW_NUMBER() OVER (PARTITION BY constructor_id ORDER BY year) AS run_key
        FROM season_constructor_standing
        WHERE position_number <= 3 AND year <= :history_end
    ), runs AS (
        -- runs are found over the full history, then kept if they overlap the chosen seasons
        SELECT constructor_id, MIN(year) AS first_season, MAX(year) AS last_season,
               COUNT(*) AS length
        FROM top3
        GROUP BY constructor_id, run_key
    )
"""


def top3_runs(engine: sqlalchemy.Engine, first: int, last: int) -> pd.DataFrame:
    """Each unbroken run of consecutive seasons a team finished in the top 3 (question 4c).

    Runs are worked out over the full history and kept if they overlap first..last,
    so seasons outside the range still count towards a run's length (spec.md, "Top-3 run").
    Columns: constructor_id, team (display name), first_season, last_season, length,
    ongoing (True if the run reaches 2025, the last season of the spec's history).
    """
    return read_sql(
        engine,
        TOP3_RUNS_SQL + """
        SELECT r.constructor_id, c.name AS team, r.first_season, r.last_season, r.length,
               r.last_season = :history_end AS ongoing
        FROM runs r
        JOIN constructor c ON c.id = r.constructor_id
        WHERE r.first_season <= :last AND r.last_season >= :first
        ORDER BY r.first_season, r.last_season, c.name
        """,
        {"first": first, "last": last, "history_end": HISTORY_LAST_SEASON},
    )


def top3_run_summary(engine: sqlalchemy.Engine, first: int, last: int) -> pd.DataFrame:
    """How many top-3 runs overlap first..last, their median length and the longest (question 4d).

    Columns: runs, median_length, longest. One row.
    """
    return read_sql(
        engine,
        TOP3_RUNS_SQL + """
        SELECT COUNT(*) AS runs,
               PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY length) AS median_length,
               MAX(length) AS longest
        FROM runs
        WHERE first_season <= :last AND last_season >= :first
        """,
        {"first": first, "last": last, "history_end": HISTORY_LAST_SEASON},
    )


NOTE_2007 = ("2007: McLaren won 8 of 17 races but was excluded from the championship, "
             "so its wins are not in the top-3 share.")

# Hand-written: why a season's official points differ from the race-by-race sum, for every team
# that differs since 2000. The database records the gap, not the reason. Tests pin each gap's size.
TIE_OUT_REASONS = {
    (2000, "mclaren"): "points deducted (10)",
    (2007, "mclaren"): NOTE_2007,
    (2018, "force-india"): ("changed owners mid-season, so the official table splits it in two: 52 points for "
                            "Racing Point Force India and 0 for the excluded original team, whose 59 race points "
                            "before the change do not count"),
    (2020, "racing-point"): "points deducted (15)",
}


def points_tie_out(engine: sqlalchemy.Engine, first: int, last: int) -> pd.DataFrame:
    """Each team's official season points against its race-by-race points, one row per team per season.

    Race-by-race points are race_result plus sprint_race_result points. A team with several
    standings rows in a season (one per engine supplier before 1986, or the two 2018 Force India
    entries) is added up as one team. difference = race_points - official; 0 means it ties out.
    Columns: year, constructor_id, team, official, race_points, difference.
    """
    return read_sql(
        engine,
        """
        WITH official AS (
            SELECT year, constructor_id, SUM(points) AS official
            FROM season_constructor_standing
            WHERE year BETWEEN :a AND :b
            GROUP BY year, constructor_id
        ), races AS (
            SELECT r.year, x.constructor_id, SUM(x.points) AS race_points
            FROM (SELECT race_id, constructor_id, points FROM race_result
                  UNION ALL
                  SELECT race_id, constructor_id, points FROM sprint_race_result) x
            JOIN race r ON r.id = x.race_id
            WHERE r.year BETWEEN :a AND :b
            GROUP BY r.year, x.constructor_id
        )
        SELECT o.year, o.constructor_id, c.name AS team, o.official,
               COALESCE(p.race_points, 0) AS race_points,
               COALESCE(p.race_points, 0) - o.official AS difference
        FROM official o
        LEFT JOIN races p ON p.year = o.year AND p.constructor_id = o.constructor_id
        JOIN constructor c ON c.id = o.constructor_id
        ORDER BY o.year, o.official DESC
        """,
        {"a": first, "b": last},
    )
