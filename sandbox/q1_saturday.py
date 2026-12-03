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
from f1_style import MUTED, NEUTRAL, RED, pct  # noqa: E402
import q1_data as q  # noqa: E402
from race_chart import race_chart  # noqa: E402

f1.setup()


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def slot_season(_engine):
    return q.load_slot_season(_engine)


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def pole_win(_engine, first, last):
    return q.pole_win(_engine, first, last)


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def back_of_grid(_engine, first, last):
    return q.back_of_grid(_engine, first, last)


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def by_slot(_engine, first, last):
    return q.by_slot(_engine, slot_season(_engine), first, last)


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def pole_by_type(_engine, first, last):
    return q.pole_win_by_type(_engine, first, last)


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def comeback_pool(_engine, first, last):
    return q.load_comebacks(_engine, first, last)


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def finish_grid(_engine, first, last):
    return q.load_finish_grid(_engine, first, last)


engine = get_engine()
ss = slot_season(engine)

with st.sidebar:
    st.markdown('<div class="eyebrow">Race control</div>', unsafe_allow_html=True)
    first, last = st.slider("Seasons", 1958, 2025, (2000, 2025), key="sat_seasons")
    st.caption("Starters only. Grid slot is where the car actually started, after penalties.")

pw = pole_win(engine, first, last)
slots = by_slot(engine, first, last)
back = back_of_grid(engine, first, last)
if pw.empty or slots.empty:
    charts.nothing_to_show("these seasons")
    st.stop()

latest_pw, latest_back = pw.iloc[-1], back.iloc[-1]
s = slots.set_index("slot")
yr = int(latest_pw.year)
period = f"{first}–{last}" if first != last else str(last)

f1.header("Gridline Motorsport · Product review · Saturday: does where you start decide where you finish?",
          "Qualifying ", "package",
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
race_chart(f1.mark_eras(f1.skin(trend, 340), first, last), pw["year"], pw["rate"], trace=0, height=340, team="McLaren")

# By track type, as one line: the split showed no real difference, so it doesn't earn a chart.
TRACK_NAMES = {"RACE": "permanent racetracks", "STREET": "street circuits", "ROAD": "road courses"}
MIN_RACES = 20  # fewer races than this is too few to compare
pt = pole_by_type(engine, first, last).set_index("circuit_type")
parts = [f"<b>{pct(pt.loc[k, 'rate'])}</b> on {name} ({int(pt.loc[k, 'races'])} races"
         + (", too few to compare)" if pt.loc[k, "races"] < MIN_RACES else ")")
         for k, name in TRACK_NAMES.items() if k in pt.index]
if parts:
    f1.note(f"By track type, {period}, pole won " + "; ".join(parts) + ".")

with st.expander("Watch: a pole lap on a street circuit, Singapore 2025", icon=":material/play_circle:"):
    st.video("https://www.youtube.com/watch?v=UsYE6ctkLEg")
    st.caption("George Russell's pole lap, 2025 Singapore Grand Prix. Video: FORMULA 1 on YouTube (embedded).")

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

# ---- What's a better Saturday worth? (calculator) -------------------------------
st.markdown('<span class="sector ghost">What\'s a better Saturday worth?</span>', unsafe_allow_html=True)
c1, c2 = st.columns(2)
with c1:
    pick = st.select_slider("A team usually starts", options=list(range(3, 21)), value=8,
                            format_func=lambda v: f"P{v}", key="calc_from")
with c2:
    gain = st.select_slider("The qualifying package gains it", options=list(range(1, min(pick, 11))),
                            value=min(3, pick - 1), format_func=lambda v: f"{v} place" + ("s" if v > 1 else ""))
    # no key on purpose: when the start slot changes the options change, and the control resets cleanly
new = pick - gain


def finish_mix(slot):
    return fg[fg["slot"] == slot].set_index("finish")["share"].reindex(range(1, 23), fill_value=0)


r0, r1, mix0, mix1 = s.loc[pick], s.loc[new], finish_mix(pick), finish_mix(new)
st.markdown(f'<div class="sec-title">Starting P{new} instead of P{pick}: podium chance '
            f'{pct(r0.podium_rate)} → {pct(r1.podium_rate)}</div>'
            f'<div class="sec-note">What each result was worth from P{new} compared with P{pick}, {period}, '
            "based on how cars from those slots actually finished. Read it as the value of the grid slot, "
            "not a promise: teams that qualify well also tend to have faster race cars.</div>",
            unsafe_allow_html=True)
f1.tower([
    {"label": f"Win from P{new}", "value": pct(r1.win_rate), "delta": r1.win_rate - r0.win_rate,
     "versus": f"vs P{pick}"},
    {"label": f"Podium from P{new}", "value": pct(r1.podium_rate), "delta": r1.podium_rate - r0.podium_rate,
     "versus": f"vs P{pick}"},
    {"label": f"Points from P{new}", "value": pct(r1.points_rate), "delta": r1.points_rate - r0.points_rate,
     "versus": f"vs P{pick}"},
    {"label": f"Did not finish from P{new}", "value": pct(mix1[22]), "delta": mix1[22] - mix0[22],
     "versus": f"vs P{pick}", "good": "down"},
])
labels = [f"P{i}" for i in range(1, 21)] + ["21+", "OUT"]
bar = go.Figure()
for slot, mix, color in [(pick, mix0, NEUTRAL), (new, mix1, RED)]:
    bar.add_trace(go.Bar(x=labels, y=mix.values, name=f"Started P{slot}", marker_color=color,
                         marker_line_width=0,
                         hovertemplate=f"Started P{slot} → finish %{{x}}: %{{y:.1%}}<extra></extra>"))
bar.update_layout(barmode="group", bargap=0.25, showlegend=False)
bar.update_xaxes(title="Finishing position", type="category", showgrid=False)
bar.update_yaxes(tickformat=".0%", rangemode="tozero")
charts.show(f1.skin(bar, 300))
f1.legend([(NEUTRAL, f"Started P{pick}"), (RED, f"Started P{new}, with the package")], "bars start at zero")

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
race_chart(f1.mark_eras(f1.skin(line, 340), first, last), back["year"], back["points_rate"], trace=0, height=340, team="Aston Martin")

# ---- Comeback finder: the real races behind the rates ---------------------------
st.markdown('<span class="sector ghost">Comeback finder</span>', unsafe_allow_html=True)
c1, c2 = st.columns([3, 2])
with c1:
    min_slot = st.select_slider("Started from", options=list(range(2, 21)), value=11,
                                format_func=lambda v: f"P{v} or lower", key="cb_slot")
with c2:
    result = st.segmented_control("And still got", list(q.RESULTS), default="Podium", key="cb_result") or "Podium"
cb = q.comebacks(comeback_pool(engine, first, last), min_slot, result)
starts = int(ss[ss["year"].between(first, last) & (ss["slot"] >= min_slot)]["starters"].sum())
verb = {"Win": "won", "Podium": "reached the podium", "Points": "scored points"}[result]
if cb.empty:
    title = f"No car from P{min_slot} or lower {verb} in {period}"
else:
    top = cb.iloc[0]
    title = (f"{len(cb):,} times a car from P{min_slot} or lower {verb} in {period}. Biggest climb: "
             f"{top.driver}, P{top.started} to P{top.finished}, {top.race} {top.year}")
f1.section("Comeback finder", title,
           f"Every race in {period} where a starter from grid slot {min_slot} or lower got this result, biggest "
           "climb first. Use the season slider in Race control to change the years.")
f1.tower([
    {"label": "Comebacks", "value": f"{len(cb):,}"},
    {"label": f"Starts from P{min_slot}+", "value": f"{starts:,}"},
    {"label": "Comeback rate", "value": pct(len(cb) / starts) if starts else "–"},
])
if not cb.empty:
    st.dataframe(
        cb[["year", "race", "driver", "team", "started", "finished", "gained"]], hide_index=True, width="stretch",
        column_config={
            "year": st.column_config.NumberColumn("Year", format="%d"),
            "race": "Grand Prix", "driver": "Driver", "team": "Team",
            "started": st.column_config.NumberColumn("Started", format="P%d"),
            "finished": st.column_config.NumberColumn("Finished", format="P%d"),
            "gained": st.column_config.ProgressColumn("Places gained", format="+%d", min_value=0, max_value=25),
        },
    )

st.markdown('<div class="checker" style="margin-top:36px"></div>', unsafe_allow_html=True)
