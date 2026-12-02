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

