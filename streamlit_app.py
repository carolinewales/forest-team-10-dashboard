"""The dashboard's screens. Run it with:  streamlit run streamlit_app.py

Every query lives in dashboard/metrics.py and every chart is drawn with
dashboard/charts.py, laid out as design.md draws each screen.

Rule for a public app on a shared login: no box where a viewer can type SQL.
Filters (dropdowns, sliders, dates) pass values to the queries as parameters.
"""

import streamlit as st

from dashboard import charts, db, metrics

st.set_page_config(page_title="Gridline dashboard", layout="wide")


# Cached for ten minutes: every viewer shares one answer instead of each
# sending the same query to the server.
@st.cache_data(ttl=600)
def load_pole_win_rate(first, last):
    return metrics.pole_win_rate(db.get_engine(), first, last)


@st.cache_data(ttl=600)
def load_grid_slot_results(first, last):
    return metrics.grid_slot_results(db.get_engine(), first, last)


@st.cache_data(ttl=600)
def load_grid_finish_probabilities(first, last):
    return metrics.grid_finish_probabilities(db.get_engine(), first, last)


@st.cache_data(ttl=600)
def load_back_of_grid_rates(first, last):
    return metrics.back_of_grid_rates(db.get_engine(), first, last)


@st.cache_data(ttl=600)
def load_mechanical_rates(first, last):
    return metrics.mechanical_rates(db.get_engine(), first, last)


def season_tile(label, df, col, kind="percent"):
    """Latest season in range against the range average; one season alone has no comparison."""
    latest, avg = df[col].iloc[-1], df[col].mean()
    delta = latest - avg if len(df) > 1 else None
    return {"label": label, "value": latest, "kind": kind, "delta": delta, "versus": "vs range average"}


def saturday():
    lo, hi = st.sidebar.slider("Seasons", 1958, 2025, (2000, 2025), key="saturday_seasons")
    pole = load_pole_win_rate(lo, hi)
    slots = load_grid_slot_results(lo, hi)
    cells = load_grid_finish_probabilities(lo, hi)
    back = load_back_of_grid_rates(lo, hi)

    pole_rate = pole["pole_win_rate"].iloc[-1]
    st.title("Saturday")
    st.write(f"Pole won {charts.fmt(pole_rate, 'percent')} of races in {hi}; a car starting 11th or lower "
             f"reached the podium {charts.fmt(back['podium_rate'].iloc[-1], 'percent')} of the time.")
    charts.kpi_row([
        season_tile("Races won from pole", pole, "pole_win_rate"),
        season_tile("Points rate, 11th or lower", back, "points_rate"),
        season_tile("Podium rate, 11th or lower", back, "podium_rate"),
    ])

    # 1a
    charts.headline(f"Pole won {charts.fmt(pole_rate, 'percent')} of races in {hi}",
                    f"Share of races won from grid slot 1, by season, {lo}–{hi}.")
    charts.show(charts.trend_line(pole.rename(columns={"year": "Season", "pole_win_rate": "Pole-win share"}),
                                  "Season", "Pole-win share", kind="percent"))

    # 1b
    by_slot = slots.set_index("slot")["win_rate"]
    charts.headline(f"Grid slot 1 wins {charts.fmt(by_slot.get(1, 0), 'percent')}; "
                    f"slot 20 wins {charts.fmt(by_slot.get(20, 0), 'percent')}",
                    f"Chance of each finishing slot by starting slot, {lo}–{hi}. Share of all starters from "
                    "that slot, so non-finishers make a row add up to less than 100%. Pit-lane starts left out.")
    charts.show(charts.heat_grid(
        cells.rename(columns={"start_slot": "Start slot", "finish_slot": "Finish slot"}),
        "Start slot", "Finish slot", "probability"))
    table = slots.rename(columns={"slot": "Grid slot", "starters": "Starters", "avg_finish": "Average finish",
                                  "win_rate": "Win rate", "podium_rate": "Podium rate"})
    st.dataframe(table[["Grid slot", "Starters", "Average finish", "Win rate", "Podium rate"]],
                 hide_index=True, column_config={
                     "Average finish": st.column_config.NumberColumn(format="%.2f"),
                     "Win rate": st.column_config.NumberColumn(format="percent"),
                     "Podium rate": st.column_config.NumberColumn(format="percent"),
                 })

    # 1c (its podium rate is the third tile: it sits near 1%, so a line would lie flat on zero)
    pts = back["points_rate"].iloc[-1]
    charts.headline(f"{charts.fmt(pts, 'percent')} of cars starting 11th or lower scored points in {hi}",
                    f"Share of starters from grid slot 11 or lower who finished in the points, {lo}–{hi}.")
    charts.show(charts.trend_line(back.rename(columns={"year": "Season", "points_rate": "Points rate, 11th or lower"}),
                                  "Season", "Points rate, 11th or lower", kind="percent"))


def race_day():
    lo, hi = st.sidebar.slider("Seasons", 1994, 2025, (2000, 2025), key="race_day_seasons")
    mech = load_mechanical_rates(lo, hi)

    first, latest = mech["mech_rate"].iloc[0], mech["mech_rate"].iloc[-1]
    first_text, latest_text = charts.fmt(first, "percent"), charts.fmt(latest, "percent")
    top10_text = charts.fmt(mech["top10_rate"].iloc[-1], "percent")
    if first_text == latest_text:  # one season chosen, or no change at the precision shown
        takeaway, short_takeaway = f"were {latest_text} ({hi})", f"were {latest_text}"
    else:
        verb = "fell" if latest < first else "rose"
        takeaway = f"{verb} from {first_text} ({lo}) to {latest_text} ({hi})"
        short_takeaway = f"{verb} to {latest_text}"

    st.title("Race day")
    st.write(f"Mechanical retirements {takeaway}; among cars starting in the top 10 the rate was "
             f"{top10_text} in {hi}.")
    charts.kpi_row([
        {"label": "Mechanical retirement rate", "value": latest, "kind": "percent",
         "delta": latest - first if len(mech) > 1 else None, "versus": f"vs {lo}", "lower_is_better": True},
        season_tile("Top-10 starters' mechanical rate", mech, "top10_rate") | {"lower_is_better": True},
    ])

    st.header("Reliability")
    # 2a and 2b share one scale, so the two lines can be compared by eye.
    axis_top = mech[["mech_rate", "top10_rate"]].max().max() * 1.1
    left, right = st.columns(2)
    with left:  # 2a
        charts.headline(f"Mechanical retirements {short_takeaway}",
                        f"Share of race starters who retired with a mechanical failure, by season, {lo}–{hi}. "
                        "Accidents and collisions are not counted.")
        fig = charts.trend_line(mech.rename(columns={"year": "Season", "mech_rate": "Mechanical retirement rate"}),
                                "Season", "Mechanical retirement rate", kind="percent")
        charts.show(fig.update_yaxes(range=[0, axis_top]))
    with right:  # 2b
        charts.headline(f"Top-10 starters were at {top10_text}",
                        f"The same share, counting only starters from grid slots 1–10, by season, {lo}–{hi}. "
                        "Accidents and collisions are not counted.")
        fig = charts.trend_line(mech.rename(columns={"year": "Season", "top10_rate": "Top-10 starters' mechanical rate"}),
                                "Season", "Top-10 starters' mechanical rate", kind="percent")
        charts.show(fig.update_yaxes(range=[0, axis_top]))


st.navigation([
    st.Page(saturday, title="Saturday", default=True),
    st.Page(race_day, title="Race day"),
]).run()
