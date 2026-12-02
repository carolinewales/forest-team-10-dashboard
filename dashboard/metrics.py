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
