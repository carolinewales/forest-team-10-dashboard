"""Market (Q4): do a few teams take nearly all the success, and who is the chasing pack?

Part of the sandbox app: run  sandbox/app.py  (see its docstring). Sandbox only.
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).parent)]

import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from dashboard import charts, metrics  # noqa: E402
from dashboard.db import get_engine  # noqa: E402
import f1_style as f1  # noqa: E402
from f1_style import INK, MUTED, NEUTRAL, RED, pct  # noqa: E402
import q2_q4_data as q  # noqa: E402
from race_chart import race_chart  # noqa: E402

f1.setup()


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def standings(_e):
    return q.load_standings(_e)


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def tie_out(_e):
    return metrics.points_tie_out(_e, 1958, 2025)


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def needs(_e, season):
    return metrics.package_fit(metrics.team_race_profile(_e, season), metrics.team_pit_stops(_e, season, season))


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def top3_share(_e, first, last):
    return q.top3_share(_e, first, last)


engine = get_engine()
st_all = standings(engine)
runs_all = q.top3_runs(st_all)

with st.sidebar:
    st.markdown('<div class="eyebrow">Race control</div>', unsafe_allow_html=True)
    first, last = f1.seasons(1958, "mk_seasons")
    season = st.selectbox("Chasing-pack season", list(range(2025, 1957, -1)), key="mk_season")
    st.caption("Top 3 = positions 1–3 in the official constructors' championship. "
               "The season picker drives the chasing-pack leaderboard only.")

share = top3_share(engine, first, last)
runs = q.runs_overlapping(runs_all, first, last).sort_values(["first", "team"])
if share.empty:
    charts.nothing_to_show("these seasons")
    st.stop()
s1 = share.iloc[-1]
yr = int(s1.year)
period = f"{first}–{last}" if first != last else str(last)
pack = q.chasing_pack(st_all, season)
ties = tie_out(engine)


def season_tie_chip(year):
    """Anne's rule, for one season: do every team's race-by-race points add up to its official total?"""
    t = ties[ties.year == year]
    off = t[t.difference != 0]
    if off.empty:
        f1.tie(f"TIES OUT · {year} · {len(t)} of {len(t)} teams",
               "race-by-race points equal the official constructors' standings")
        return
    why = []
    for r in off.head(3).itertuples():
        reason = metrics.TIE_OUT_REASONS.get(
            (year, r.constructor_id), f"{r.difference:+,.0f} race by race, an older scoring rule or official adjustment")
        why.append(reason if reason.startswith(str(year)) else f"{r.team}: {reason}")  # the 2007 note names its team
    if len(off) > 3:
        why.append(f"+{len(off) - 3} more")
    f1.tie(f"OFFICIAL · {year} · {len(t) - len(off)} of {len(t)} teams tie race by race",
           " · ".join(why) + ". Points shown are the official figures.", warn=True)
lead = pack.iloc[0] if not pack.empty else None

lede = (f"The top 3 took <b>{pct(s1.points_share)}</b> of points and <b>{pct(s1.wins_share)}</b> of wins "
        f"in {yr}")
lede += f"; {lead.team} leads a chasing pack of <b>{len(pack)}</b> in {season}." if lead is not None else "."
f1.banner("https://upload.wikimedia.org/wikipedia/commons/thumb/b/b9/2019_Chinese_Grand_Prix_podium_%2846896881704%29.jpg/"
          "1920px-2019_Chinese_Grand_Prix_podium_%2846896881704%29.jpg",
          "Champagne on the podium, 2019 Chinese Grand Prix", "Flickr user 77326563@N06, CC BY-SA 2.0, via Wikimedia Commons",
          "https://commons.wikimedia.org/wiki/File:2019_Chinese_Grand_Prix_podium_(46896881704).jpg", y=45)
f1.header("Gridline Motorsport · Product review · Who to sell to", "Mar", "ket", lede)
f1.tower([
    {"label": f"Top-3 share of points · {yr}", "value": pct(s1.points_share),
     "delta": s1.points_share - share.points_share.mean(), "versus": "vs avg", "good": "down"},
    {"label": f"Top-3 share of wins · {yr}", "value": pct(s1.wins_share),
     "delta": s1.wins_share - share.wins_share.mean(), "versus": "vs avg", "good": "down"},
    {"label": "Median top-3 run", "value": "<small>".join(charts.fmt(runs.length.median(), "seasons").split(" ")) + "</small>"},
    {"label": "Longest top-3 run", "value": f'{runs.length.max():.0f}<small>seasons</small>'},
])

# ---- Sector 1 · 4a: how much the top 3 take ---------------------------------------
lo, hi = share.loc[share.points_share.idxmin()], share.loc[share.points_share.idxmax()]
f1.section("Sector 1 · 4a  The big three",
           f"The top 3 took {pct(s1.points_share)} of points in {yr}",
           f"Share of all points (red) and race wins (gray) that went to the top-3 teams, by season. "
           f"Lowest points share: {int(lo.year)} at {pct(lo.points_share)}; highest: {int(hi.year)} at "
           f"{pct(hi.points_share)}.")
fig = go.Figure()
for col, color, name in [("points_share", RED, "Points"), ("wins_share", MUTED, "Wins")]:
    fig.add_trace(go.Scatter(x=share.year, y=share[col], mode="lines", line={"color": color, "width": 3},
                             fill="tozeroy" if col == "points_share" else None, fillcolor="rgba(225,6,0,0.10)",
                             hovertemplate=f"%{{x}} · {name}: %{{y:.1%}}<extra></extra>"))
    fig.add_annotation(x=yr, y=s1[col], text=f"<b>{name.upper()} {pct(s1[col])}</b>", showarrow=False,
                       xanchor="left", xshift=34, yshift=8 if col == "wins_share" else -8,
                       font={"color": color, "size": 12})
fig.update_xaxes(showgrid=False, range=[first - 0.5, last + 0.5])
fig.update_yaxes(tickformat=".0%", range=[0, 1.08])
race_chart(f1.mark_eras(f1.skin(fig, 360), first, last), share.year, share.points_share, trace=0, height=360, team="Red Bull")
clean = ties[ties.year.between(first, last)].groupby("year").difference.apply(lambda d: (d == 0).all())
odd = clean[~clean].index.tolist()
odd_txt = ", ".join(map(str, odd[:8])) + (f" and {len(odd) - 8} more" if len(odd) > 8 else "")
f1.tie(f"{clean.sum()} of {len(clean)} seasons add up race by race",
       (f"{odd_txt} include official adjustments; every share uses the official figures" if odd
        else "every team's points equal the official standings"), warn=bool(odd))

# ---- Sector 2 · 4b: the chasing pack, as a timing tower -----------------------
if lead is None:
    f1.section("Sector 2 · 4b  Chasing pack", f"No chasing pack in {season}", "")
    season_tie_chip(season)
else:
    all_s = st_all[st_all.year == season].dropna(subset=["position"]).sort_values("position")
    third = all_s.loc[all_s.position == 3, "points"].iloc[0]
    pack_pts, total = pack.points.sum(), all_s.points.sum()
    f1.section("Sector 2 · 4b  Chasing pack",
               f"{lead.team} led the chasing pack, {lead.gap:,.0f} points behind 3rd",
               f"Official constructors' standings, {season}. The top 3 are dimmed for reference; bars show points "
               f"against the champion's; the gap column is points behind 3rd ({third:,.0f}). Change the season in the sidebar.")
    season_tie_chip(season)
    f1.tower([
        {"label": f"Teams in the pack · {season}", "value": f"{len(pack)}"},
        {"label": "Pack's share of points", "value": pct(pack_pts / total if total else 0)},
        {"label": "Closest gap to P3", "value": f'{lead.gap:,.0f}<small>pts</small>'},
    ])
    peak = max(all_s.points.max(), 1)
    rows = []
    for k, r in enumerate(all_s.itertuples()):
        cls = "top" if r.position <= 3 else ("lead" if r.position == 4 else "")
        gap = "—" if r.position <= 3 else f"+{third - r.points:,.0f}"
        if r.position == 4:
            rows.append('<div class="cut">— CHASING PACK —</div>')
        rows.append(
            f'<div class="row {cls}" style="--d:{0.05 * k:.2f}s"><div class="pos">P{int(r.position)}</div>'
            f'<div class="team">{r.team}</div><div class="pts">{r.points:,.0f} pts</div>'
            f'<div class="bar"><i style="width:{r.points / peak * 100:.1f}%"></i></div>'
            f'<div class="gap">{gap}</div></div>')
    st.markdown(f'<div class="board">{"".join(rows)}</div>', unsafe_allow_html=True)
    with st.expander("Exact figures: chasing pack"):
        st.dataframe(pack[["position", "team", "points", "gap"]], hide_index=True, width="stretch",
                     column_config={"position": st.column_config.NumberColumn("Position", format="P%d"),
                                    "team": "Team",
                                    "points": st.column_config.NumberColumn("Points", format="localized"),
                                    "gap": st.column_config.NumberColumn("Gap to 3rd", format="localized")})

    # ---- Which package each chasing team needs: Saturday and Sunday signals --------
    fit, field_mech, field_stop = needs(engine, season)
    fit = pack[["constructor_id", "position", "team"]].merge(fit, on="constructor_id", how="left")
    # Anne builds one package: "Either" means the team would buy whichever she builds.
    fit["would_buy"] = [("Either" if q and r else "Qualifying" if q else "Race day" if r else "Neither")
                        for q, r in zip(fit.qualifying.fillna(False), fit.race_day.fillna(False))]
    n_q, n_r = int(fit.qualifying.fillna(False).sum()), int(fit.race_day.fillna(False).sum())
    f1.section("Sector 2 · 4b+  Who would buy which package",
               f"In {season}, build the qualifying package and {n_q} of {len(fit)} chasing teams look like buyers; "
               f"build the race-day package and {n_r} do",
               f"A likely buyer of the qualifying package: the team's cars gained places in races on average, so where "
               f"they started held them back. Of the race-day package: the team broke down more often than the field "
               f"({pct(field_mech)}). Pit stop times are shown for reference: teams differ by fractions of a second, "
               "worth little. Anne builds one package; a team that fits both would buy either. These are signals for "
               "the sales pitch; the call stays Anne's.")
    st.dataframe(
        fit[["position", "team", "avg_grid", "avg_finish", "places_gained", "mech_rate", "median_stop", "would_buy"]],
        hide_index=True, width="stretch",
        column_config={
            "position": st.column_config.NumberColumn("Position", format="P%d"),
            "team": "Team",
            "avg_grid": st.column_config.NumberColumn("Avg start", format="%.1f", help="Average starting place"),
            "avg_finish": st.column_config.NumberColumn("Avg finish", format="%.1f",
                                                        help="Average finishing place, cars that finished"),
            "places_gained": st.column_config.NumberColumn("Places gained", format="%+.2f",
                                                           help="Average places gained from start to finish"),
            "mech_rate": st.column_config.NumberColumn("Breakdown rate", format="percent",
                                                       help="Share of starts ending in a mechanical failure"),
            "median_stop": st.column_config.NumberColumn("Median stop (s)", format="%.2f",
                                                         help="The team's typical pit stop, in seconds"),
            "would_buy": st.column_config.TextColumn("Would buy", help="Which package the team looks likely to buy; Either: whichever Anne builds"),
        })

# ---- Sector 3 · 4c/4d: dynasties ------------------------------------------------
if runs.empty:
    f1.section("Sector 3 · 4c  Dynasties", "No top-3 runs in these seasons", "")
else:
    longest = runs.index[runs.length == runs.length.max()]  # every run tied for longest
    f1.section("Sector 3 · 4c · 4d  Dynasties", charts.runs_takeaway(runs),
               f"Every unbroken run of seasons a team spent in the top 3 that overlaps {period}. Runs are "
               f"measured over the full history, so a run can start before the chosen seasons. "
               f"Median run {charts.fmt(runs.length.median(), 'seasons')}, longest {charts.fmt(runs.length.max(), 'seasons')}.")
    order = runs.sort_values(["first", "last"])
    labels = [f"{t} · {a}–{b}" for t, a, b in zip(order.team, order["first"], order["last"])]
    colors = [RED if i in longest else (INK if o else NEUTRAL)
              for i, o in zip(order.index, order.ongoing)]
    tl = go.Figure(go.Bar(
        base=order["first"] - 0.45, x=order.length - 0.1, y=labels, orientation="h",
        marker_color=colors, marker_line_width=0,
        text=[f"{n} ▶" if o else str(n) for n, o in zip(order.length, order.ongoing)],
        textposition="outside", textangle=0, cliponaxis=False, textfont={"color": MUTED, "size": 12},
        customdata=order[["team", "first", "last", "length"]].values,
        hovertemplate="<b>%{customdata[0]}</b><br>%{customdata[1]}–%{customdata[2]} · "
                      "%{customdata[3]} seasons<extra></extra>"))
    tl.update_yaxes(autorange="reversed", showgrid=False, title=None)
    # Right edge past the latest run's end (a run can outlast the chosen seasons), with room for its label.
    tl.update_xaxes(range=[min(first, order["first"].min()) - 1, max(last, order["last"].max()) + 2], title=None, dtick=5)
    charts.show(f1.skin(tl, 26 * len(order) + 60))
    f1.legend([(RED, "Longest run"), (INK, "Still going ▶"), (NEUTRAL, "Ended")])
    with st.expander("Exact figures: top-3 runs"):
        st.dataframe(order[["team", "first", "last", "length", "ongoing"]], hide_index=True, width="stretch",
                     column_config={"team": "Team", "first": st.column_config.NumberColumn("First season", format="%d"),
                                    "last": st.column_config.NumberColumn("Last season", format="%d"),
                                    "length": "Seasons", "ongoing": "Still going"})

st.markdown('<div class="checker" style="margin-top:36px"></div>', unsafe_allow_html=True)
