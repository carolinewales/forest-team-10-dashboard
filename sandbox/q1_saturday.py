"""Saturday (Q1): how much does where a car starts decide where it finishes?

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
from f1_style import AMBER, MUTED, NEUTRAL, RED, pct  # noqa: E402
import q1_data as q  # noqa: E402
from race_chart import race_chart  # noqa: E402

f1.setup()


@st.cache_data(ttl=600)
def slot_season(_engine):
    return q.load_slot_season(_engine)


@st.cache_data(ttl=600)
def pole_win(_engine, first, last):
    return q.pole_win(_engine, first, last)


@st.cache_data(ttl=600)
def finish_grid(_engine, first, last):
    return q.load_finish_grid(_engine, first, last)


engine = get_engine()
ss = slot_season(engine)

with st.sidebar:
    st.markdown('<div class="eyebrow">Race control</div>', unsafe_allow_html=True)
    first, last = st.slider("Seasons", 1958, 2025, (2000, 2025), key="sat_seasons")
    st.caption("Starters only. Grid slot is where the car actually started, after penalties.")

pw = pole_win(engine, first, last)
slots = q.by_slot(ss, first, last)
back = q.back_of_grid(ss, first, last)
if pw.empty or slots.empty:
    charts.nothing_to_show("these seasons")
    st.stop()

latest_pw, latest_back = pw.iloc[-1], back.iloc[-1]
s = slots.set_index("slot")
yr = int(latest_pw.year)
period = f"{first}–{last}" if first != last else str(last)

f1.header("Gridline Motorsport · Product review · The qualifying package's case", "Satur", "day",
          f"Pole won <b>{pct(latest_pw.rate)}</b> of races in {yr}. Start 11th or lower and you reached "
          f"the podium just <b>{pct(latest_back.podium_rate)}</b> of the time.")
f1.tower([
    {"label": f"Won from pole · {yr}", "value": pct(latest_pw.rate),
     "delta": latest_pw.rate - pw.rate.mean(), "versus": f"vs {period} avg"},
    {"label": f"Points from P11+ · {yr}", "value": pct(latest_back.points_rate),
     "delta": latest_back.points_rate - back.points_rate.mean(), "versus": "vs avg"},
    {"label": f"Podium from P11+ · {yr}", "value": pct(latest_back.podium_rate),
     "delta": latest_back.podium_rate - back.podium_rate.mean(), "versus": "vs avg"},
])

# ---- Formation lap: start vs average finish ---------------------------------
gain_back = (s.loc[11:20].index - s.loc[11:20, "avg_finish"]).mean()
f1.section("Formation lap",
           f"Start P1, finish P{s.loc[1, 'avg_finish']:.1f}. Start P20, finish P{s.loc[20, 'avg_finish']:.1f}.",
           f"Average finish of classified finishers from each grid slot, {period}. Above the dashed line = "
           f"places gained. Cars from P11–P20 gain {gain_back:.1f} places on average, but retirements are "
           "left out, which flatters the back of the grid.", ghost=True)
fig = go.Figure()
fig.add_trace(go.Scatter(x=[1, 20], y=[1, 20], mode="lines", hoverinfo="skip",
                         line={"color": MUTED, "dash": "dash", "width": 1}))
fig.add_trace(go.Scatter(
    x=s.index, y=s["avg_finish"], mode="markers+lines",
    line={"color": RED, "width": 3},
    marker={"size": 11, "color": "#0E0F13", "line": {"color": RED, "width": 3}},
    customdata=s[["win_rate", "podium_rate", "points_rate", "starters"]].values,
    hovertemplate="<b>Start %{x}</b><br>Average finish P%{y:.2f}<br>Win %{customdata[0]:.1%} · "
                  "Podium %{customdata[1]:.1%} · Points %{customdata[2]:.1%}"
                  "<br>%{customdata[3]:,} starters<extra></extra>",
))
fig.add_annotation(x=18.6, y=19.4, text="NO CHANGE", showarrow=False, font={"color": MUTED, "size": 10})
fig.update_xaxes(title="Starting slot", tickvals=list(range(1, 21)), ticktext=[f"P{i}" for i in range(1, 21)],
                 range=[0.5, 20.5], showgrid=False)
fig.update_yaxes(title="Average finish", tickvals=[1, 5, 10, 15, 20], ticktext=["P1", "P5", "P10", "P15", "P20"],
                 range=[20.5, 0.5])
race_chart(f1.skin(fig, 400), s.index, s["avg_finish"], trace=1, height=400)

# ---- Sector 1 · 1a ------------------------------------------------------------
f1.section("Sector 1 · 1a", f"Pole won {pct(latest_pw.rate)} of races in {yr}",
           f"Share of races won from grid slot 1, by season. {period} average: {pct(pw.rate.mean())}. "
           "Dotted lines mark rule changes.")
trend = charts.trend_line(pw, "year", "rate", "percent")
trend.update_traces(line={"width": 3}, fill="tozeroy", fillcolor="rgba(225,6,0,0.10)")
trend.add_hline(y=pw.rate.mean(), line={"color": MUTED, "dash": "dash", "width": 1},
                annotation_text=f"AVG {pct(pw.rate.mean())}", annotation_position="bottom left",
                annotation_font={"color": MUTED, "size": 10})
trend.update_xaxes(range=[first - 0.5, last + 0.5])  # fixed axes: no rescaling while the car draws
trend.update_yaxes(tickformat=".0%", range=[0, max(pw["rate"].max() * 1.12, 0.05)])
race_chart(f1.mark_eras(f1.skin(trend, 340), first, last), pw["year"], pw["rate"], trace=0, height=340)

# ---- Sector 2 · 1b ------------------------------------------------------------
w20 = s.loc[20, "win_rate"]
f1.section("Sector 2 · 1b",
           f"P1 wins {pct(s.loc[1, 'win_rate'])}. P20 " + ("never wins." if w20 == 0 else f"wins {pct(w20)}."),
           f"Where cars from each starting slot finished, {period}. Brighter = more likely. "
           "21+ groups finishes past 20th; OUT = not classified (retired, disqualified).")
fg = finish_grid(engine, first, last)
grid_fig = charts.heat_grid(fg, "slot", "finish", "share")
grid_fig.update_traces(
    colorscale=[[0, "#121419"], [0.15, "#3A0D0C"], [0.45, "#9A0A05"], [1, "#FF2A1F"]],
    xgap=2, ygap=2, hovertemplate="<b>Start P%{y} → finish %{x}</b>: %{z:.1%}<extra></extra>",
)
grid_fig.update_xaxes(title="Finishing position", tickvals=list(range(1, 23)),
                      ticktext=[str(i) for i in range(1, 21)] + ["21+", "OUT"], showgrid=False)
grid_fig.update_yaxes(title="Starting slot", tickvals=list(range(1, 21)),
                      ticktext=[f"P{i}" for i in range(1, 21)], showgrid=False)
charts.show(f1.skin(grid_fig, 560))

st.markdown('<span class="sector ghost">Pick your grid slot</span>', unsafe_allow_html=True)
pick = st.select_slider("Starting slot", options=list(range(1, 21)), value=11,
                        format_func=lambda v: f"P{v}", label_visibility="collapsed")
row = fg[fg["slot"] == pick].set_index("finish")["share"].reindex(range(1, 23), fill_value=0)
r = s.loc[pick]
f1.tower([
    {"label": f"Win from P{pick}", "value": pct(r.win_rate)},
    {"label": f"Podium from P{pick}", "value": pct(r.podium_rate)},
    {"label": f"Points from P{pick}", "value": pct(r.points_rate)},
    {"label": f"Did not finish from P{pick}", "value": pct(row[22])},
])
colors = [RED if f <= 3 else AMBER if f == 22 else NEUTRAL for f in row.index]
bar = go.Figure(go.Bar(
    x=[f"P{i}" for i in range(1, 21)] + ["21+", "OUT"], y=row.values, marker_color=colors,
    marker_line_width=0, texttemplate="%{y:.1%}", textposition="outside", cliponaxis=False,
    textfont={"color": MUTED, "size": 11}, hovertemplate="Finish %{x}: %{y:.1%}<extra></extra>",
))
bar.update_xaxes(title="Finishing position", type="category", showgrid=False)
bar.update_yaxes(visible=False, rangemode="tozero")
charts.show(f1.skin(bar, 280))
f1.legend([(RED, "Podium"), (NEUTRAL, "Other finishes"), (AMBER, "Did not finish")], "bars start at zero")

with st.expander("Full timing sheet: every starting slot"):
    table = slots[["slot", "starters", "avg_finish", "win_rate", "podium_rate", "points_rate"]]
    st.dataframe(
        table, hide_index=True, width="stretch",
        column_config={
            "slot": st.column_config.NumberColumn("Starting slot", format="P%d"),
            "starters": st.column_config.NumberColumn("Starters", format="localized"),
            "avg_finish": st.column_config.NumberColumn("Average finish", format="%.2f"),
            "win_rate": st.column_config.NumberColumn("Win rate", format="percent"),
            "podium_rate": st.column_config.NumberColumn("Podium rate", format="percent"),
            "points_rate": st.column_config.NumberColumn("Points rate", format="percent"),
        },
    )

# ---- Sector 3 · 1c ------------------------------------------------------------
f1.section("Sector 3 · 1c",
           f"{pct(latest_back.points_rate)} of cars from P11+ scored in {yr}; "
           f"{pct(latest_back.podium_rate)} reached the podium",
           "Share of starters from grid slot 11 or lower who scored points (red) or reached the podium (gray), "
           "by season. Points systems changed over the years, so points rates across eras are not like for like.")
line = go.Figure()
for col, color, name in [("points_rate", RED, "Points"), ("podium_rate", MUTED, "Podium")]:
    line.add_trace(go.Scatter(x=back["year"], y=back[col], mode="lines", name=name,
                              line={"color": color, "width": 3},
                              hovertemplate=f"%{{x}} · {name}: %{{y:.1%}}<extra></extra>"))
    end = back.iloc[-1]
    line.add_annotation(x=end["year"], y=end[col], text=f"<b>{name.upper()} {pct(end[col])}</b>",
                        showarrow=False, xanchor="left", xshift=34, font={"color": color, "size": 12})
line.update_xaxes(title=None, showgrid=False, range=[first - 0.5, last + 0.5])
line.update_yaxes(title=None, tickformat=".0%", range=[0, max(back["points_rate"].max() * 1.12, 0.05)])
race_chart(f1.mark_eras(f1.skin(line, 340), first, last), back["year"], back["points_rate"], trace=0, height=340)

st.markdown('<div class="checker" style="margin-top:36px"></div>', unsafe_allow_html=True)
