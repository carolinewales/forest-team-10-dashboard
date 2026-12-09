"""Race day (Q2 reliability, Q3 pit crew): the race-day package's case.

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
from f1_style import AMBER, GRID, INK, MUTED, NEUTRAL, RED, pct  # noqa: E402
import q2_q4_data as q  # noqa: E402
from race_chart import race_chart  # noqa: E402

f1.setup()


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def reliability(_e):
    return q.load_reliability(_e)


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def causes(_e, first, last):
    return q.load_causes(_e, first, last)


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def team_stops(_e):
    return q.load_team_stops(_e)


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def places(_e):
    return q.load_places(_e)


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def place_value(_e, season):
    return metrics.season_place_value(_e, season).iloc[0]


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def pack_gaps(_e, first, last):
    return metrics.chasing_pack_gaps(_e, first, last).gap


engine = get_engine()
rel_all, ts_all, pl_all = reliability(engine), team_stops(engine), places(engine)

with st.sidebar:
    st.markdown('<div class="eyebrow">Race control</div>', unsafe_allow_html=True)
    first, last = f1.seasons(1994, "rd_seasons")
    st.caption("Mechanical = a car part failed. Crashes, punctures, wheel nuts and running out of fuel "
               "don't count. Pit stops longer than twice the race's median are left out.")

rel = rel_all[rel_all.year.between(first, last)]
if rel.empty:
    charts.nothing_to_show("these seasons")
    st.stop()
r0, r1 = rel.iloc[0], rel.iloc[-1]
y0, y1 = int(r0.year), int(r1.year)
period = f"{first}–{last}" if first != last else str(last)
pl = q.places_summary(pl_all, first, last).set_index("grp")
has_stops = {"Faster", "Slower"} <= set(pl.index)

lede = (f"Mechanical retirements fell from <b>{pct(r0.mech_rate)}</b> ({y0}) to <b>{pct(r1.mech_rate)}</b> "
        f"({y1})")
if has_stops:
    edge = pl.loc["Faster", "avg_gained"] - pl.loc["Slower", "avg_gained"]
    lede += f"; faster pit stops are worth just <b>{edge:+.2f}</b> places."
f1.header("Gridline Motorsport · Product review · Sunday: do reliability and pit stops decide results?",
          "Race-day ", "package", lede)

tiles = [
    {"label": f"Mechanical retirements · {y1}", "value": pct(r1.mech_rate),
     "delta": r1.mech_rate - r0.mech_rate, "versus": f"vs {y0}", "good": "down"},
    {"label": f"Top-10 starters, mechanical · {y1}", "value": pct(r1.top10_rate),
     "delta": r1.top10_rate - rel.top10_rate.mean(), "versus": "vs avg", "good": "down"},
]
if has_stops:
    tiles.append({"label": f"Places gained, faster stoppers · {period}",
                  "value": f'{pl.loc["Faster", "avg_gained"]:.2f}',
                  "delta": edge, "delta_unit": " places", "versus": "vs slower"})
f1.tower(tiles)

# ---- Sector 1 · 2a + 2b: reliability -----------------------------------------
f1.section("Sector 1 · 2a · 2b  Reliability",
           f"Mechanical retirements fell to {pct(r1.mech_rate)} in {y1}; "
           f"{pct(r1.top10_rate)} for cars starting in the top 10",
           "Share of starters retiring with a mechanical failure, by season: all starters (teal) and "
           "starters from the top 10 (gray). Dotted lines mark rule changes.")
fig = go.Figure()
upper = "mech_rate" if r1.mech_rate >= r1.top10_rate else "top10_rate"  # keep the two end labels apart
for col, color, name, short in [("mech_rate", RED, "All starters", "ALL"),
                                ("top10_rate", MUTED, "Top-10 starters", "TOP 10")]:
    fig.add_trace(go.Scatter(x=rel.year, y=rel[col], mode="lines", line={"color": color, "width": 3},
                             fill="tozeroy" if col == "mech_rate" else None, fillcolor="rgba(225,6,0,0.10)",
                             hovertemplate=f"%{{x}} · {name}: %{{y:.1%}}<extra></extra>"))
    fig.add_annotation(x=y1, y=r1[col], text=f"<b>{short} {pct(r1[col])}</b>", showarrow=False,
                       xanchor="left", xshift=34, yshift=9 if col == upper else -9,
                       font={"color": color, "size": 12})
fig.update_xaxes(showgrid=False, range=[first - 0.5, last + 0.5])
fig.update_yaxes(tickformat=".0%", range=[0, max(rel[["mech_rate", "top10_rate"]].max().max() * 1.12, 0.05)])
race_chart(f1.mark_eras(f1.skin(fig, 386), first, last, rows=3), rel.year, rel.mech_rate, trace=0, height=386, team="Mercedes")

# What breaks: the parts behind those retirements, for an era the viewer picks. When the seasons span 2014,
# the headline compares the two eras, so the chart answers Anne: is breaking down still a big problem?
if first < 2014 <= last:
    pre, post = causes(engine, first, 2013), causes(engine, 2014, last)
    n_pre, n_post = pre.n.sum() / (2014 - first), post.n.sum() / (last - 2013)
    t_pre, t_post = pre.iloc[0], post.iloc[0]
    s_pre, s_post = t_pre.n / pre.n.sum(), t_post.n / post.n.sum()
    runner = post.iloc[1]
    f1.section("What breaks", f"Breakdowns are rarer and spread out: {n_pre:.0f} a season before 2014, "
                              f"{n_post:.0f} a season since",
               f"Before 2014, {t_pre.cause.lower()} failures caused {pct(s_pre)} of mechanical retirements. Since "
               f"2014 the top cause {'is still ' + t_post.cause.lower() + ', but' if t_post.cause == t_pre.cause else 'is ' + t_post.cause.lower() + ','} "
               f"at just {pct(s_post)}, close to {runner.cause.lower()} ({pct(runner.n / post.n.sum())}): "
               "no single weak part is left to fix. "
               "Pick an era to see its ten most common causes.", ghost=True)
else:
    st.markdown('<span class="sector ghost">What breaks</span>', unsafe_allow_html=True)
eras = {f"All · {period}": (first, last)}
if first < 2014 <= last:
    eras[f"Before hybrid · {first}–2013"] = (first, 2013)
    eras[f"Hybrid era · 2014–{last}"] = (2014, last)
era = st.segmented_control("Era", list(eras), default=list(eras)[0], label_visibility="collapsed") or list(eras)[0]
all_causes = causes(engine, *eras[era])
cz = all_causes.head(10)
if cz.empty:
    charts.nothing_to_show("this era")
else:
    total = all_causes.n.sum()
    top = cz.iloc[0]
    f1.note(f"<b style='color:{INK}'>{top.cause}</b> failures ended {int(top.n):,} of the {int(total):,} "
            f"mechanical retirements in this era ({pct(top.n / total)}). The ten most common causes:")
    cb = go.Figure(go.Bar(
        x=cz.n, y=cz.cause, orientation="h", marker_color=[RED] + [NEUTRAL] * (len(cz) - 1),
        texttemplate="%{x:,}", textposition="outside", cliponaxis=False, textfont={"color": MUTED},
        hovertemplate="%{y}: %{x:,} retirements<extra></extra>"))
    cb.update_yaxes(categoryorder="total ascending", title=None, showgrid=False)
    cb.update_xaxes(visible=False, rangemode="tozero")
    charts.show(f1.skin(cb, 34 * len(cz) + 40))

# ---- Sector 2 · 3a: pit wall ---------------------------------------------------
ts = ts_all[ts_all.year.between(first, last)].dropna(subset=["position"])
if ts.empty:
    f1.section("Sector 2 · 3a  Pit wall", "No pit-stop data for these seasons", "")
    charts.nothing_to_show("pit stops in these seasons")
else:
    champ = ts[(ts.year == ts.year.max()) & (ts.position == 1)]
    default_team = champ.team.iloc[0] if not champ.empty else ts.team.iloc[0]
    teams = sorted(ts.team.unique())
    latest = ts[ts.year == ts.year.max()].sort_values("position")
    c = latest[latest.team == default_team].iloc[0] if default_team in latest.team.values else latest.iloc[0]
    f1.section("Sector 2 · 3a  Pit wall",
               f"{c.team} had a {c.median_stop:.3f} s median stop in {int(c.year)} and finished P{int(c.position)}",
               f"One dot per team per season, {max(first, int(ts.year.min()))}–{last}: median pit-lane time "
               "(whole trip through the pit lane, not just the stationary time) against final championship "
               "position. Pick a team to light up its seasons. Pit-lane times depend on the circuit and the era "
               "(refuelling stops before 2010 were longer), so compare dots from the same season.")
    team = st.selectbox("Team", teams, index=teams.index(default_team), key="rd_team")
    mine = ts[ts.team == team].sort_values("year")
    rest = ts[ts.team != team]
    sc = go.Figure()
    sc.add_trace(go.Scatter(
        x=rest.median_stop, y=rest.position, mode="markers",
        marker={"color": NEUTRAL, "size": 9, "opacity": .6},
        customdata=rest[["team", "year", "stops"]].values,
        hovertemplate="%{customdata[0]} %{customdata[1]}<br>Median stop %{x:.3f} s · P%{y}"
                      "<br>%{customdata[2]} stops<extra></extra>"))
    # Seasons that land close together at the same position would print their year tags on top of
    # each other: send neighbours' tags to opposite sides of their dots.
    spots = {}
    for _, row in mine.sort_values("median_stop", ascending=False).groupby("position"):  # screen order: axis runs slow → fast
        prev, flip = None, False
        for i, x in row.median_stop.items():
            near = prev is not None and abs(x - prev) < 0.8
            flip = (not flip) if near else False
            spots[i] = ("top right" if flip else "top left") if near or flip else "top center"
            if near and spots.get(last_i) == "top center":
                spots[last_i] = "top left" if flip else "top right"
            prev, last_i = x, i
    sc.add_trace(go.Scatter(
        x=mine.median_stop, y=mine.position, mode="markers+text",
        marker={"color": RED, "size": 13, "line": {"color": "#fff", "width": 1.5}},
        text=mine.year.astype(str).str[-2:].radd("'"), textposition=[spots[i] for i in mine.index],
        textfont={"color": INK, "size": 10},
        customdata=mine[["team", "year", "stops"]].values,
        hovertemplate="<b>%{customdata[0]} %{customdata[1]}</b><br>Median stop %{x:.3f} s · P%{y}"
                      "<br>%{customdata[2]} stops<extra></extra>"))
    sc.update_xaxes(title="Median pit-lane time (s) · faster →", autorange="reversed")
    sc.update_yaxes(title="Championship position", autorange="reversed", dtick=1)
    charts.show(f1.skin(sc, 460))
    f1.legend([(RED, team), (NEUTRAL, "Other teams")], "left-to-right = slower to faster; top = champion")

with st.expander("Watch: the record 1.80-second pit stop, Qatar 2023", icon=":material/play_circle:"):
    st.video("https://www.youtube.com/watch?v=tRBOiq-Q6_s")
    st.caption("McLaren services Lando Norris in 1.80s, 2023 Qatar Grand Prix. Video: FORMULA 1 on YouTube "
               "(embedded). Note: the clip's 1.80s is the stationary time; our chart measures time in the pit lane.")

# ---- Sector 3 · 3b: the pit stop duel -------------------------------------------
f1.section("Sector 3 · 3b  Pit stop duel",
           (f"Faster stoppers gained {pl.loc['Faster', 'avg_gained']:.2f} places, slower "
            f"{pl.loc['Slower', 'avg_gained']:.2f}") if has_stops else "No pit-stop data for these seasons",
           f"Places gained from grid to finish, {period}, for classified finishers with at least one counted "
           "stop. Faster = the driver's average stop in that race beat the race's median.")
if has_stops:
    top_gain = max(pl.avg_gained.max(), 0.01)
    lanes = []
    for grp, color in [("Faster", RED), ("Slower", NEUTRAL)]:
        v, n = pl.loc[grp, "avg_gained"], int(pl.loc[grp, "n"])
        lanes.append(f'<div class="lane"><div class="who">{grp} stops</div>'
                     f'<div class="track"><i style="width:{max(v, 0) / top_gain * 100:.1f}%;background:{color}">'
                     f'</i></div><div class="num">+{v:.2f}<small>{n:,} driver-races</small></div></div>')
    st.markdown(f'<div class="duel">{"".join(lanes)}</div>', unsafe_allow_html=True)

    # Why the bar is half a place: what a per-race edge is worth over a season, for a two-car team,
    # against the gaps between neighbouring chasing-pack teams (current points system, from 2010).
    pv, gaps = place_value(engine, last), pack_gaps(engine, max(first, 2010), last)
    if len(gaps) and pv.races:
        def worth(places):  # season points for a two-car team, and the share of gaps it would close
            pts = places * int(pv.races) * 2 * pv.points_per_place
            return pts, (gaps <= pts).mean()
        edge = pl.loc["Faster", "avg_gained"] - pl.loc["Slower", "avg_gained"]
        (p_bar, s_bar), (p_edge, s_edge) = worth(0.5), worth(edge)
        f1.note(f"<br><b style='color:{INK}'>Why half a place?</b> Over a {int(pv.races)}-race season ({last}), "
                f"half a place per car is about {p_bar:.0f} points, enough to pass the team ahead in "
                f"{s_bar:.0%} of chasing-pack gaps since {max(first, 2010)}. Faster stops' {edge:+.2f} is about "
                f"{p_edge:.0f} points, enough {s_edge:.0%} of the time.")

    by = q.places_by_season(pl_all, first, last)
    if len(by) > 1:
        f1.note("<br>Season by season: how many more places faster stoppers gained than slower ones "
                "(above zero = faster stops paid off).")
        ed = go.Figure()
        ed.add_hline(y=0, line={"color": MUTED, "width": 1})
        ed.add_trace(go.Bar(x=by.year, y=by.edge, marker_color=[RED if v > 0 else AMBER for v in by.edge],
                            marker_line_width=0, opacity=.35, hoverinfo="skip"))
        ed.add_trace(go.Scatter(x=by.year, y=by.edge, mode="lines+markers", line={"color": INK, "width": 2},
                                marker={"size": 6, "color": INK},
                                hovertemplate="%{x}: %{y:+.2f} places<extra></extra>"))
        pad = max(by.edge.abs().max() * 1.2, 0.2)
        ed.update_xaxes(showgrid=False, range=[by.year.min() - 0.5, by.year.max() + 0.5])
        ed.update_yaxes(title="Faster minus slower (places)", range=[-pad, pad], gridcolor=GRID)
        ed.update_layout(showlegend=False, hovermode="x")
        charts.show(f1.skin(ed, 300))
        f1.legend([(RED, "Faster stops paid off"), (AMBER, "Slower stoppers did better")])

st.markdown('<div class="checker" style="margin-top:36px"></div>', unsafe_allow_html=True)
