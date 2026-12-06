"""Market (Q4): do a few teams take nearly all the success, and who is the chasing pack?

Part of the sandbox app: run  sandbox/app.py  (see its docstring). Sandbox only.
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).parent)]

import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from dashboard import charts  # noqa: E402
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
def top3_share(_e, first, last):
    return q.top3_share(_e, first, last)


engine = get_engine()
st_all = standings(engine)
runs_all = q.top3_runs(st_all)

with st.sidebar:
    st.markdown('<div class="eyebrow">Race control</div>', unsafe_allow_html=True)
    first, last = st.slider("Seasons", 1958, 2025, (2000, 2025), key="mk_seasons")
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
    {"label": "Median top-3 run", "value": f'{runs.length.median():.0f}<small>seasons</small>'},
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

# ---- Sector 2 · 4b: the chasing pack, as a timing tower -----------------------
if lead is None:
    f1.section("Sector 2 · 4b  Chasing pack", f"No chasing pack in {season}", "")
else:
    all_s = st_all[st_all.year == season].dropna(subset=["position"]).sort_values("position")
    third = all_s.loc[all_s.position == 3, "points"].iloc[0]
    pack_pts, total = pack.points.sum(), all_s.points.sum()
    f1.section("Sector 2 · 4b  Chasing pack",
               f"{lead.team} led the chasing pack, {lead.gap:,.0f} points behind 3rd",
               f"Official constructors' standings, {season}. The top 3 are dimmed for reference; bars show points "
               f"against the champion's; the gap column is points behind 3rd ({third:,.0f}). Change the season in the sidebar.")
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

# ---- Sector 3 · 4c/4d: dynasties ------------------------------------------------
if runs.empty:
    f1.section("Sector 3 · 4c  Dynasties", "No top-3 runs in these seasons", "")
else:
    longest = runs.loc[runs.length.idxmax()]
    ongoing = runs[runs.ongoing].team.tolist()
    title = f"{longest.team}'s {longest.length}-season run is the longest"
    if ongoing:
        title += f"; {', '.join(ongoing)} still going"
    f1.section("Sector 3 · 4c · 4d  Dynasties", title,
               f"Every unbroken run of seasons a team spent in the top 3 that overlaps {period}. Runs are "
               f"measured over the full history, so a run can start before the chosen seasons. "
               f"Median run {runs.length.median():.0f} seasons, longest {runs.length.max()}.")
    order = runs.sort_values(["first", "last"])
    labels = [f"{t} · {a}–{b}" for t, a, b in zip(order.team, order["first"], order["last"])]
    colors = [RED if i == longest.name else (INK if o else NEUTRAL)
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
    tl.update_xaxes(range=[min(first, order["first"].min()) - 1, last + 1], title=None, dtick=5)
    charts.show(f1.skin(tl, 26 * len(order) + 60))
    f1.legend([(RED, "Longest run"), (INK, "Still going ▶"), (NEUTRAL, "Ended")])
    with st.expander("Exact figures: top-3 runs"):
        st.dataframe(order[["team", "first", "last", "length", "ongoing"]], hide_index=True, width="stretch",
                     column_config={"team": "Team", "first": st.column_config.NumberColumn("First season", format="%d"),
                                    "last": st.column_config.NumberColumn("Last season", format="%d"),
                                    "length": "Seasons", "ongoing": "Still going"})

st.markdown('<div class="checker" style="margin-top:36px"></div>', unsafe_allow_html=True)
