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
