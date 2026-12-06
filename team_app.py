"""The team's first screens (Saturday, Race day, Market), kept and tested. Run them with:  streamlit run team_app.py
The dashboard itself opens the F1 design: see streamlit_app.py.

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


@st.cache_data(ttl=600)
def load_team_pit_stops(first, last):
    return metrics.team_pit_stops(db.get_engine(), first, last)


@st.cache_data(ttl=600)
def load_places_gained(first, last):
    return metrics.places_gained_by_stop_speed(db.get_engine(), first, last)


@st.cache_data(ttl=600)
def load_top3_share(first, last):
    return metrics.top3_share(db.get_engine(), first, last)


@st.cache_data(ttl=600)
def load_chasing_pack(season):
    return metrics.chasing_pack(db.get_engine(), season)


@st.cache_data(ttl=600)
def load_top3_runs(first, last):
    return metrics.top3_runs(db.get_engine(), first, last)


@st.cache_data(ttl=600)
def load_top3_run_summary(first, last):
    return metrics.top3_run_summary(db.get_engine(), first, last)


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
    teams = load_team_pit_stops(lo, hi).dropna(subset=["position"])  # teams outside the championship have no position
    gained = load_places_gained(lo, hi)
    gained = gained[gained["year"].isna()].set_index("group")  # the two rows for the whole range
    champions = teams[(teams["year"] == hi) & (teams["position"] == 1)]
    have_pit = not champions.empty and {"faster", "slower"} <= set(gained.index)  # else show a note, not an error

    first, latest = mech["mech_rate"].iloc[0], mech["mech_rate"].iloc[-1]
    first_text, latest_text = charts.fmt(first, "percent"), charts.fmt(latest, "percent")
    top10_text = charts.fmt(mech["top10_rate"].iloc[-1], "percent")
    if first_text == latest_text:  # one season chosen, or no change at the precision shown
        takeaway, short_takeaway = f"were {latest_text} ({hi})", f"were {latest_text}"
    else:
        verb = "fell" if latest < first else "rose"
        takeaway = f"{verb} from {first_text} ({lo}) to {latest_text} ({hi})"
        short_takeaway = f"{verb} to {latest_text}"

    tiles = [
        {"label": "Mechanical retirement rate", "value": latest, "kind": "percent",
         "delta": latest - first if len(mech) > 1 else None, "versus": f"vs {lo}", "lower_is_better": True},
        season_tile("Top-10 starters' mechanical rate", mech, "top10_rate") | {"lower_is_better": True},
    ]
    pit_takeaway = ""
    if have_pit:
        faster, slower = gained.loc["faster"], gained.loc["slower"]
        faster_text, slower_text = (charts.fmt(g["places_gained"], "number") for g in (faster, slower))
        pit_takeaway = (f" Drivers with faster pit stops gained {faster_text} places on average, "
                        f"against {slower_text} for slower ones.")
        tiles.append({"label": "Places gained, faster stoppers", "value": faster["places_gained"], "kind": "number",
                      "delta": faster["places_gained"] - slower["places_gained"], "versus": "vs slower"})

    st.title("Race day")
    st.write(f"Mechanical retirements {takeaway}; among cars starting in the top 10 the rate was "
             f"{top10_text} in {hi}.{pit_takeaway}")
    charts.kpi_row(tiles)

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

    st.header("Pit crew")
    if not have_pit:
        charts.nothing_to_show("these seasons")
        return
    # 3a: one dot per team per season; the latest season's champion is the headline and the accent.
    champion = champions.iloc[0]
    teams = teams.assign(
        Dot=teams["team"] + " " + teams["year"].astype(str) + ", " + teams["stops"].astype(str) + " stops",
        **{"Median stop (s)": teams["median_stop"], "Championship position": teams["position"]})
    charts.headline(f"{champion['team']} had a {charts.fmt(champion['median_stop'], 'seconds')} median stop "
                    f"and won the {hi} title",
                    "Each team's median pit-stop time against its final constructors' championship position, "
                    f"one dot per team per season, {lo}-{hi}. Stops over twice the race median are left out.")
    charts.show(charts.scatter(teams, "Median stop (s)", "Championship position", "Dot",
                               x_kind="seconds", highlight=f"{champion['team']} {hi}, {champion['stops']} stops",
                               reverse_y=True))

    # 3b: two bars, drivers whose stops were faster than their race's median against slower.
    charts.headline(f"Faster stoppers gained {faster_text} places, slower {slower_text}",
                    f"Average places gained from grid to finish, by whether a driver's stops were faster or slower "
                    f"than their race's median, {lo}-{hi}.")
    bars = gained.reset_index().assign(
        Group=lambda d: d["group"].map({"faster": "Faster stops", "slower": "Slower stops"})
        + " (" + d["driver_races"].map("{:,}".format) + " driver-races)")
    # The accent stays on the faster group, the one the question is about, whichever bar is longer.
    charts.show(charts.ranked_bar(bars, "Group", "places_gained", kind="number", highlight=bars["Group"].iloc[0]))


def number_repeats(teams):
    """Some older seasons list one team twice (Cooper in 1960, once per engine maker).

    The second becomes "Cooper (entry 2)", or the chart would merge them into one bar.
    """
    entry = teams.groupby(teams).cumcount() + 1
    return teams.where(entry == 1, teams + " (entry " + entry.astype(str) + ")")


def runs_takeaway(runs):
    """4c's headline: the longest top-3 run, and the longest one still going if that is another run."""
    length = runs["length"].max()
    longest = runs[runs["length"] == length]
    ongoing = runs[runs["ongoing"]].sort_values("length", ascending=False)
    if len(longest) > 1:
        teams = longest["team"].tolist()
        text = f"{', '.join(teams[:-1])} and {teams[-1]} tie for the longest run, at {length} seasons each"
    else:
        text = f"{longest['team'].iloc[0]}'s {length}-season run is the longest"
        if longest["ongoing"].iloc[0]:
            return f"{text} and is still going"
    return text if ongoing.empty else f"{text}; {ongoing['team'].iloc[0]}'s is still going"


def market():
    lo, hi = st.sidebar.slider("Seasons", 1958, 2025, (2000, 2025), key="market_seasons")
    season = st.sidebar.selectbox("Chasing-pack season", range(2025, 1957, -1), key="chasing_pack_season",
                                  help="Changes the chasing pack only; the Seasons slider does not affect it.")
    share = load_top3_share(lo, hi)
    pack = load_chasing_pack(season)
    runs = load_top3_runs(lo, hi)
    run_summary = load_top3_run_summary(lo, hi).iloc[0]

    points_text = charts.fmt(share["top3_points_share"].iloc[-1], "percent")
    win_share = share["top3_win_share"].iloc[-1]
    wins_text = "every win" if win_share == 1 else f"{charts.fmt(win_share, 'percent')} of wins"

    team_count = pack["constructor_id"].nunique()  # teams, not rows: a team can have two
    pack["team"] = number_repeats(pack["team"])
    leader, gap = pack["team"].iloc[0], pack["gap"].iloc[0]
    if gap == 0:
        gap_text = "level on points with 3rd"
    elif gap == 1:
        gap_text = "1 point behind 3rd"
    else:
        gap_text = f"{gap:g} points behind 3rd"

    st.title("Market")
    st.write(f"The top 3 took {points_text} of points and {wins_text} in {hi}; "
             f"{leader} led a chasing pack of {team_count} in {season}.")
    charts.kpi_row([
        season_tile("Top-3 share of points", share, "top3_points_share") | {"neutral": True},
        season_tile("Top-3 share of wins", share, "top3_win_share") | {"neutral": True},
        {"label": "Median top-3 run", "value": run_summary["median_length"], "kind": "seasons"},
        {"label": "Longest top-3 run", "value": run_summary["longest"], "kind": "seasons"},
    ])

    # 4a: both lines share one scale, so they can be compared by eye.
    charts.headline(f"The top 3 took {points_text} of points in {hi}",
                    f"Share of all points (left) and of all race wins (right) that went to the top 3 teams in the "
                    f"official constructors' championship, by season, {lo}–{hi}.")
    if lo <= 2007 <= hi:
        st.caption("2007: McLaren won 8 of 17 races but was excluded from the championship, "
                   "so its wins are not in the top-3 share.")
    shares = share[["top3_points_share", "top3_win_share"]]
    scale = [shares.min().min() - 0.05, shares.max().max() + 0.05]
    for column, col, label in zip(st.columns(2), shares, ["Top-3 share of points", "Top-3 share of wins"]):
        with column:
            st.markdown(f"**{label}**")
            fig = charts.trend_line(share.rename(columns={"year": "Season", col: label}), "Season", label,
                                    kind="percent")
            charts.show(fig.update_yaxes(range=scale))

    # 4b
    charts.headline(f"{leader} led the chasing pack, {gap_text}",
                    f"Teams that finished 4th or lower in the {season} constructors' championship: official season "
                    "points, and how many points each was behind the 3rd-placed team.")
    table = pack.rename(columns={"team": "Team", "position": "Position", "points": "Points", "gap": "Gap to 3rd"})
    fig = charts.ranked_bar(table, "Team", "Points", kind="count", highlight=leader, top=len(table))
    # Half points were awarded in some seasons, so show them; teams level on points stay in championship order.
    fig.update_traces(texttemplate="%{x:,}", hovertemplate="%{y}: %{x:,}<extra></extra>")
    charts.show(fig.update_yaxes(categoryorder="array", categoryarray=table["Team"][::-1]))
    st.dataframe(table[["Team", "Position", "Points", "Gap to 3rd"]], hide_index=True)
    if team_count < len(pack) or pack["also_top3"].any():
        st.caption("In this season a team can be listed more than once, by engine maker, and can also be in the top 3.")

    # 4c (4d is answered by the two run tiles)
    charts.headline(runs_takeaway(runs),
                    "Unbroken runs of consecutive seasons in the top 3 of the official constructors' championship. "
                    f"Every run that overlaps {lo}–{hi} is listed at its full length, including seasons outside "
                    "that range. Ongoing: the run reaches 2025.")
    table = runs.sort_values(["length", "first_season"], ascending=[False, True]).rename(columns={
        "team": "Team", "first_season": "First season", "last_season": "Last season", "length": "Length"})
    # Seasons as text, so "2025 (ongoing)" fits and both columns line up.
    table = table.astype({"First season": str, "Last season": str})
    table.loc[table["ongoing"], "Last season"] += " (ongoing)"
    st.dataframe(table[["Team", "First season", "Last season", "Length"]], hide_index=True,
                 column_config={"Length": st.column_config.NumberColumn(help="Seasons in a row")})


st.navigation([
    st.Page(saturday, title="Saturday", default=True),
    st.Page(race_day, title="Race day"),
    st.Page(market, title="Market"),
]).run()
