"""Q1 sandbox: how much does where a car starts decide where it finishes?

Run from the repo root (the theme flags keep the team's config.toml untouched):
  streamlit run sandbox/q1_saturday.py --server.enableStaticServing true --theme.base dark --theme.primaryColor "#E10600" \
      --theme.backgroundColor "#0E0F13" --theme.secondaryBackgroundColor "#16181E" --theme.textColor "#F2F3F5"
Sandbox only (q1-sandbox branch): race-broadcast look, built on dashboard/charts.py.
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).parent)]

import plotly.graph_objects as go  # noqa: E402
import streamlit as st  # noqa: E402

from dashboard import charts  # noqa: E402
from dashboard.db import get_engine  # noqa: E402
import q1_data as q  # noqa: E402
from race_chart import race_chart  # noqa: E402

st.set_page_config(page_title="Saturday · Gridline", layout="wide")

# ---- Palette: one racing-red accent, carbon neutrals, amber for "didn't finish" ----
RED, AMBER, GREEN = "#E10600", "#FFB800", "#2BD96B"
INK, MUTED, GRID, CARD = "#F2F3F5", "#8A919C", "#262A32", "#16181E"
NEUTRAL = "#4A515C"
FONT = "Titillium Web, Segoe UI, sans-serif"
charts.ACCENT, charts.NEUTRAL = RED, NEUTRAL  # the house helpers read these at call time

ERAS = {1983: "flat-bottom", 1994: "refuelling returns", 2010: "refuelling banned",
        2011: "DRS", 2014: "hybrid era", 2017: "wider cars", 2022: "ground effect"}

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Titillium+Web:ital,wght@0,400;0,600;0,700;0,900;1,900&display=swap');
html, body, [class*="css"], .stMarkdown, p, label, .stCaption {{ font-family: {FONT}; }}
.block-container {{ padding-top: 1.2rem; max-width: 1280px; }}
h1, h2, h3, h4 {{ font-family: {FONT} !important; letter-spacing: -0.01em; }}
[data-testid="stSidebar"] {{ border-right: 1px solid {GRID}; }}
.checker {{ height: 10px; margin: 0 0 18px;
  background: repeating-conic-gradient({INK} 0 25%, #0E0F13 0 50%) 0 0 / 10px 10px; opacity: .85; }}
.hero {{ display: flex; align-items: center; justify-content: space-between; gap: 24px; }}
.eyebrow {{ color: {RED}; font-weight: 700; letter-spacing: .22em; font-size: .8rem; text-transform: uppercase; }}
.title {{ font-weight: 900; font-style: italic; font-size: 3.6rem; line-height: 1; margin: 4px 0 6px;
  text-transform: uppercase; letter-spacing: -0.02em; }}
.title span {{ color: {RED}; }}
.lights {{ display: flex; gap: 10px; padding: 12px 16px; background: #000; border-radius: 10px;
  border: 1px solid {GRID}; }}
.lights i {{ width: 26px; height: 26px; border-radius: 50%; background: {RED};
  box-shadow: 0 0 14px {RED}aa, inset 0 -3px 6px #0006; }}
.lede {{ font-size: 1.35rem; font-weight: 600; color: {INK}; margin: 14px 0 22px; max-width: 980px; }}
.lede b {{ color: {RED}; }}
.tower {{ display: grid; gap: 12px; margin-bottom: 8px; }}
.tile {{ background: {CARD}; border: 1px solid {GRID}; border-left: 5px solid {RED};
  border-radius: 4px 10px 10px 4px; padding: 14px 18px 12px; }}
.tile .lab {{ color: {MUTED}; font-size: .78rem; letter-spacing: .14em; text-transform: uppercase; font-weight: 600; }}
.tile .val {{ font-size: 2.6rem; font-weight: 900; font-style: italic; line-height: 1.05; color: {INK}; }}
.tile .del {{ font-size: .85rem; font-weight: 700; }}
.kerb {{ height: 8px; margin: 34px 0 22px; border-radius: 2px;
  background: repeating-linear-gradient(90deg, {RED} 0 28px, {INK} 28px 56px); opacity: .9; }}
.sector {{ display: inline-block; background: {RED}; color: #fff; font-weight: 900; font-style: italic;
  padding: 2px 12px; border-radius: 3px; letter-spacing: .12em; font-size: .78rem; margin-bottom: 6px;
  text-transform: uppercase; }}
.sector.ghost {{ background: transparent; border: 1px solid {RED}; color: {RED}; }}
.sec-title {{ font-size: 1.7rem; font-weight: 700; margin: 2px 0 2px; color: {INK}; }}
.sec-note {{ color: {MUTED}; font-size: .92rem; margin-bottom: 6px; }}
.legend-dot {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin: 0 5px 0 12px; }}

/* ---- Motion ------------------------------------------------------------- */
/* Background layer: optional video, carbon weave, speed streaks. Content sits above it. */
html, body, [data-testid="stApp"], [data-testid="stAppViewContainer"], [data-testid="stMain"],
[data-testid="stHeader"] {{ background: transparent !important; }}
html, body {{ background: #0E0F13 !important; }}
[data-testid="stSidebar"] > div {{ background: #16181Ef2 !important; }}
.bgfx {{ position: fixed; inset: 0; z-index: -1; pointer-events: none; overflow: hidden;
  background: repeating-linear-gradient(45deg, #ffffff05 0 2px, transparent 2px 6px),
              radial-gradient(ellipse at 70% -10%, #E1060022, transparent 60%), #0E0F13; }}
.bgfx video {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: .28;
  filter: grayscale(.4) contrast(1.1); }}
.bgfx .shade {{ position: absolute; inset: 0;
  background: linear-gradient(180deg, #0E0F13cc 0%, #0E0F13ee 55%, #0E0F13 100%); }}
.bgfx .streak {{ position: absolute; left: 0; height: 2px; width: 32vw; border-radius: 2px; opacity: 0;
  background: linear-gradient(90deg, transparent, {RED}, #fff8, transparent);
  animation: streak linear infinite; }}
@keyframes streak {{ 0% {{ transform: translateX(-40vw); opacity: 0; }} 10% {{ opacity: .55; }}
  90% {{ opacity: .55; }} 100% {{ transform: translateX(140vw); opacity: 0; }} }}

/* Start lights: on one by one, then all out. */
.lights i {{ background: #2A0503; box-shadow: inset 0 -3px 6px #0008;
  animation: lighton .12s var(--d) forwards, lightout .1s 3.1s forwards; }}
@keyframes lighton {{ to {{ background: {RED}; box-shadow: 0 0 18px {RED}, 0 0 4px #fff6 inset; }} }}
@keyframes lightout {{ to {{ background: #2A0503; box-shadow: inset 0 -3px 6px #0008; }} }}
.lights-wrap {{ text-align: center; }}
.lights-wrap .go {{ color: {INK}; font-weight: 900; font-style: italic; letter-spacing: .3em; font-size: .8rem;
  margin-top: 8px; opacity: 0; animation: go .5s 3.15s forwards; }}
@keyframes go {{ from {{ opacity: 0; transform: scale(1.6); letter-spacing: .8em; }}
  to {{ opacity: 1; transform: none; }} }}

/* Title launches in with a motion-blur skew; tiles drop in like a timing tower. */
.title {{ animation: launch .9s cubic-bezier(.2,.9,.2,1) both; }}
@keyframes launch {{ from {{ opacity: 0; transform: translateX(-80px) skewX(-18deg); filter: blur(8px); }}
  to {{ opacity: 1; transform: none; filter: none; }} }}
.eyebrow, .lede {{ animation: fadeup .7s .25s both; }}
@keyframes fadeup {{ from {{ opacity: 0; transform: translateY(12px); }} to {{ opacity: 1; transform: none; }} }}
.tile {{ position: relative; overflow: hidden; animation: tower .55s cubic-bezier(.2,.9,.2,1) both;
  animation-delay: var(--d, 0s); }}
@keyframes tower {{ from {{ opacity: 0; transform: translateX(-30px); }} to {{ opacity: 1; transform: none; }} }}
.tile::after {{ content: ""; position: absolute; inset: 0; transform: translateX(-100%);
  background: linear-gradient(100deg, transparent 30%, #ffffff14 50%, transparent 70%);
  animation: sheen 1.1s calc(var(--d, 0s) + .5s) ease-out forwards; }}
@keyframes sheen {{ to {{ transform: translateX(100%); }} }}
.tile:hover {{ border-left-color: #fff; transform: translateY(-2px); transition: transform .15s; }}

/* Kerbs roll sideways; sections slide up as they scroll into view. */
.kerb {{ background-size: 56px 100%; animation: kerb 2.4s linear infinite; }}
@keyframes kerb {{ to {{ background-position: 56px 0; }} }}
@supports (animation-timeline: view()) {{
  .sector, .sec-title {{ animation: fadeup linear both; animation-timeline: view();
    animation-range: entry 0% entry 60%; }}
}}
.lights {{ position: relative; }}

/* Respect viewers who turn motion off. */
@media (prefers-reduced-motion: reduce) {{
  *, *::before, *::after {{ animation: none !important; transition: none !important; }}
  .lights i {{ background: {RED}; }}
  .lights-wrap .go, .tile, .title {{ opacity: 1; }}
  .bgfx video, .bgfx .streak {{ display: none; }}
}}
</style>
""", unsafe_allow_html=True)

# Background layer. Drop a licence-free clip at sandbox/static/bg.mp4 and it plays behind the page.
VIDEO = Path(__file__).parent / "static" / "bg.mp4"
streaks = "".join(
    f'<span class="streak" style="top:{top}%;animation-duration:{dur}s;animation-delay:-{delay}s"></span>'
    for top, dur, delay in [(8, 2.6, .4), (17, 1.9, 1.3), (29, 3.1, 2.0), (41, 2.2, .9), (53, 2.8, 1.7),
                            (64, 1.7, .2), (72, 3.4, 2.6), (83, 2.4, 1.1), (92, 2.0, 1.9)]
)
video = ('<video autoplay muted loop playsinline src="app/static/bg.mp4"></video>'
         if VIDEO.is_file() else "")
st.markdown(f'<div class="bgfx">{video}<div class="shade"></div>{streaks}</div>', unsafe_allow_html=True)


@st.cache_data(ttl=600)
def slot_season(_engine):
    return q.load_slot_season(_engine)


@st.cache_data(ttl=600)
def races(_engine):
    return q.load_races(_engine)


@st.cache_data(ttl=600)
def finish_grid(_engine, first, last):
    return q.load_finish_grid(_engine, first, last)


def pct(x):
    return charts.fmt(x, "percent")


def skin(fig, height):
    """Broadcast look for any chart: carbon background, light type, faint grid."""
    fig.update_layout(height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font={"family": FONT, "color": INK, "size": 14}, showlegend=False,
                      margin={"l": 0, "r": 70, "t": 10, "b": 0},
                      hoverlabel={"bgcolor": "#000", "bordercolor": RED, "font": {"family": FONT, "color": INK}})
    fig.update_xaxes(color=MUTED, gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    fig.update_yaxes(color=MUTED, gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    return fig


def mark_eras(fig, first, last):
    """Dotted line and short label for each rule change inside the range."""
    for i, (year, label) in enumerate((y, l) for y, l in ERAS.items() if first < y <= last):
        fig.add_vline(x=year, line={"color": "#3A3F49", "dash": "dot", "width": 1})
        fig.add_annotation(x=year, y=1.07 if i % 2 == 0 else 1.0, yref="paper", text=label.upper(),
                           showarrow=False, xanchor="left", xshift=3,
                           font={"size": 10, "color": MUTED, "family": FONT})
    fig.update_layout(margin={"t": 36})
    return fig


def section(tag, title, note, ghost=False):
    st.markdown(f'<div class="kerb"></div><span class="sector{" ghost" if ghost else ""}">{tag}</span>'
                f'<div class="sec-title">{title}</div><div class="sec-note">{note}</div>',
                unsafe_allow_html=True)


def tower(tiles):
    """Timing-tower tiles: label, big italic number, delta (green up, amber down)."""
    html = []
    for k, t in enumerate(tiles):
        delay = 0.35 + 0.15 * k
        delta = ""
        if t.get("delta") is not None:
            up = t["delta"] >= 0
            delta = (f'<div class="del" style="color:{GREEN if up else AMBER}">'
                     f'{"▲" if up else "▼"} {abs(t["delta"]) * 100:.1f} pts {t.get("versus", "")}</div>')
        html.append(f'<div class="tile" style="--d:{delay:.2f}s"><div class="lab">{t["label"]}</div>'
                    f'<div class="val">{t["value"]}</div>{delta}</div>')
    st.markdown(f'<div class="tower" style="grid-template-columns:repeat({len(tiles)},1fr)">'
                + "".join(html) + "</div>", unsafe_allow_html=True)


engine = get_engine()
ss, rc = slot_season(engine), races(engine)

with st.sidebar:
    st.markdown(f'<div class="eyebrow">Race control</div>', unsafe_allow_html=True)
    first, last = st.slider("Seasons", 1958, 2025, (2000, 2025))
    st.caption("Starters only. Grid slot is where the car actually started, after penalties.")

pw = q.pole_win(ss, rc, first, last)
slots = q.by_slot(ss, first, last)
back = q.back_of_grid(ss, first, last)
if pw.empty or slots.empty:
    charts.nothing_to_show("these seasons")
    st.stop()

latest_pw, latest_back = pw.iloc[-1], back.iloc[-1]
s = slots.set_index("slot")
yr = int(latest_pw.year)
period = f"{first}–{last}" if first != last else str(last)

# ---- Header -----------------------------------------------------------------
st.markdown(f"""
<div class="checker"></div>
<div class="hero">
  <div>
    <div class="eyebrow">Gridline Motorsport · Product review · The qualifying package's case</div>
    <div class="title">Satur<span>day</span></div>
  </div>
  <div class="lights-wrap">
    <div class="lights">{"".join(f'<i style="--d:{0.5 + 0.5 * k:.1f}s"></i>' for k in range(5))}</div>
    <div class="go">LIGHTS OUT</div>
  </div>
</div>
<div class="lede">Pole won <b>{pct(latest_pw.rate)}</b> of races in {yr}. Start 11th or lower and
you reached the podium just <b>{pct(latest_back.podium_rate)}</b> of the time.</div>
""", unsafe_allow_html=True)

tower([
    {"label": f"Won from pole · {yr}", "value": pct(latest_pw.rate),
     "delta": latest_pw.rate - pw.rate.mean(), "versus": f"vs {period} avg"},
    {"label": f"Points from P11+ · {yr}", "value": pct(latest_back.points_rate),
     "delta": latest_back.points_rate - back.points_rate.mean(), "versus": "vs avg"},
    {"label": f"Podium from P11+ · {yr}", "value": pct(latest_back.podium_rate),
     "delta": latest_back.podium_rate - back.podium_rate.mean(), "versus": "vs avg"},
])

# ---- Formation lap: start vs average finish ---------------------------------
gain_back = (s.loc[11:20].index - s.loc[11:20, "avg_finish"]).mean()
section("Formation lap", f"Start P1, finish P{s.loc[1, 'avg_finish']:.1f}. Start P20, finish P{s.loc[20, 'avg_finish']:.1f}.",
        f"Average finish of classified finishers from each grid slot, {period}. Above the dashed line = "
        f"places gained. Cars from P11–P20 gain {gain_back:.1f} places on average, but retirements are left "
        "out, which flatters the back of the grid.", ghost=True)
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
race_chart(skin(fig, 400), s.index, s["avg_finish"], trace=1, height=400)

# ---- Sector 1 · 1a ------------------------------------------------------------
section("Sector 1 · 1a", f"Pole won {pct(latest_pw.rate)} of races in {yr}",
        f"Share of races won from grid slot 1, by season. {period} average: {pct(pw.rate.mean())}. "
        "Dotted lines mark rule changes.")
trend = charts.trend_line(pw, "year", "rate", "percent")
trend.update_traces(line={"width": 3}, fill="tozeroy", fillcolor="rgba(225,6,0,0.10)")
# Fixed axes so they don't rescale while the car draws the line.
trend.update_xaxes(range=[first - 0.5, last + 0.5])
trend.update_yaxes(range=[0, max(pw["rate"].max() * 1.12, 0.05)])
trend.add_hline(y=pw.rate.mean(), line={"color": MUTED, "dash": "dash", "width": 1},
                annotation_text=f"AVG {pct(pw.rate.mean())}", annotation_position="bottom left",
                annotation_font={"color": MUTED, "size": 10})
trend.update_yaxes(tickformat=".0%", rangemode="tozero")
race_chart(mark_eras(skin(trend, 340), first, last), pw["year"], pw["rate"], trace=0, height=340)

# ---- Sector 2 · 1b ------------------------------------------------------------
w20 = s.loc[20, "win_rate"]
section("Sector 2 · 1b",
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
charts.show(skin(grid_fig, 560))

st.markdown('<span class="sector ghost">Pick your grid slot</span>', unsafe_allow_html=True)
pick = st.select_slider("Starting slot", options=list(range(1, 21)), value=11,
                        format_func=lambda v: f"P{v}", label_visibility="collapsed")
row = fg[fg["slot"] == pick].set_index("finish")["share"].reindex(range(1, 23), fill_value=0)
r = s.loc[pick]
tower([
    {"label": f"Win from P{pick}", "value": pct(r.win_rate)},
    {"label": f"Podium from P{pick}", "value": pct(r.podium_rate)},
    {"label": f"Points from P{pick}", "value": pct(r.points_rate)},
    {"label": f"Did not finish from P{pick}", "value": pct(row[22])},
])
colors = [RED if f <= 3 else AMBER if f == 22 else NEUTRAL for f in row.index]
bar = go.Figure(go.Bar(
    x=[f"P{i}" for i in range(1, 21)] + ["21+", "OUT"], y=row.values, marker_color=colors,
    marker_line_width=0, texttemplate="%{y:.1%}", textposition="outside", cliponaxis=False,
    textfont={"color": MUTED, "size": 11},
    hovertemplate="Finish %{x}: %{y:.1%}<extra></extra>",
))
bar.update_xaxes(title="Finishing position", type="category", showgrid=False)
bar.update_yaxes(visible=False, rangemode="tozero")
charts.show(skin(bar, 280))
st.markdown(f'<div class="sec-note"><span class="legend-dot" style="background:{RED}"></span>Podium'
            f'<span class="legend-dot" style="background:{NEUTRAL}"></span>Other finishes'
            f'<span class="legend-dot" style="background:{AMBER}"></span>Did not finish · bars start at zero</div>',
            unsafe_allow_html=True)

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
section("Sector 3 · 1c",
        f"{pct(latest_back.points_rate)} of cars from P11+ scored in {yr}; {pct(latest_back.podium_rate)} reached the podium",
        "Share of starters from grid slot 11 or lower who scored points (red) or reached the podium (gray), "
        "by season. Points systems changed over the years, so points rates across eras are not like for like.")
line = go.Figure()
for col, color, name in [("points_rate", RED, "Points"), ("podium_rate", MUTED, "Podium")]:
    line.add_trace(go.Scatter(x=back["year"], y=back[col], mode="lines", name=name,
                              line={"color": color, "width": 3},
                              hovertemplate=f"%{{x}} · {name}: %{{y:.1%}}<extra></extra>"))
    end = back.iloc[-1]
    line.add_annotation(x=end["year"], y=end[col], text=f"<b>{name.upper()} {pct(end[col])}</b>",
                        showarrow=False, xanchor="left", xshift=8, font={"color": color, "size": 12})
line.update_xaxes(title=None, showgrid=False, range=[first - 0.5, last + 0.5])
line.update_yaxes(title=None, tickformat=".0%", range=[0, max(back["points_rate"].max() * 1.12, 0.05)])
race_chart(mark_eras(skin(line, 340), first, last), back["year"], back["points_rate"], trace=0, height=340)

st.markdown('<div class="checker" style="margin-top:36px"></div>', unsafe_allow_html=True)
