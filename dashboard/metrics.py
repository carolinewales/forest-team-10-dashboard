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
