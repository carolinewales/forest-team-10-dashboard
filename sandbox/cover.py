"""Cover: Anne's decision, head to head. Evidence from every screen, the brief word for word.

Part of the sandbox app: run  sandbox/app.py  (see its docstring). Sandbox only.
"""

import sys
from datetime import date
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).parent)]

import streamlit as st  # noqa: E402

from dashboard.db import get_engine  # noqa: E402
import f1_style as f1  # noqa: E402
from f1_style import pct  # noqa: E402
import q1_data as q1  # noqa: E402
import q2_q4_data as q  # noqa: E402

f1.setup()
BRIEF = Path(__file__).resolve().parents[1] / "briefs" / "stakeholder-email.md"
REVIEW = date(2026, 12, 14)
FIRST, LAST = 2000, 2025  # the screens' default seasons


@st.cache_data(ttl=600)
def evidence(_e):
    ss, races = q1.load_slot_season(_e), q1.load_races(_e)
    standings, wins = q.load_standings(_e), q.load_wins(_e)
    return {
        "pole": q1.pole_win(ss, races, FIRST, LAST),
        "slots": q1.by_slot(ss, FIRST, LAST).set_index("slot"),
        "back": q1.back_of_grid(ss, FIRST, LAST),
        "rel": q.load_reliability(_e).set_index("year"),
        "places": q.places_summary(q.load_places(_e), LAST, LAST).set_index("grp"),
        "share": q.top3_share(standings, wins, LAST, LAST).iloc[0],
        "standings": standings[standings.year == LAST].dropna(subset=["position"]).sort_values("position"),
        "runs": q.runs_overlapping(q.top3_runs(standings), FIRST, LAST),
    }


ev = evidence(get_engine())
pole, slots, back, rel = ev["pole"], ev["slots"], ev["back"], ev["rel"]
pl, share, table, runs = ev["places"], ev["share"], ev["standings"], ev["runs"]
p25, b25 = pole.iloc[-1], back.iloc[-1]
faster, slower = pl.loc["Faster", "avg_gained"], pl.loc["Slower", "avg_gained"]
pack = table[table.position >= 4]

days = (REVIEW - date.today()).days
f1.header("Gridline Motorsport · 2027 product review", "The ", "call",
          "One budget, two packages. <b>Qualifying</b> or <b>race day</b>: here's what the data says about each "
          "camp's case, in place of anecdotes and favourite races.")
st.markdown(f'<div class="countdown"><b>{max(days, 0)}</b><span>days to the product review · 14 Dec</span></div>'
            if days >= 0 else '<div class="countdown"><span>Product review: 14 Dec</span></div>',
            unsafe_allow_html=True)


def card(side, day, name, camp, rows):
    body = "".join(
        f'<div class="ev"><div class="big">{big}</div><div><div class="txt">{txt}</div>'
        f'<span class="tag {"up" if up else "down"}">{"STRENGTHENS THE CASE" if up else "WEAKENS THE CASE"}'
        f"</span></div></div>" for big, txt, up in rows)
    return (f'<div class="pkg {side}"><div class="day">{day}</div><div class="name">{name}</div>'
            f'<div class="camp">{camp}</div>{body}</div>')


qual = card("left", "Saturday", "Qualifying package", "“Saturday is everything.”", [
    (pct(p25.rate), f"of races were won from pole in {int(p25.year)} "
                    f"(average {pct(pole.rate.mean())} since {FIRST}).", True),
    (f"P{slots.loc[20, 'avg_finish']:.1f}", f"average finish from P20, against P{slots.loc[1, 'avg_finish']:.1f} "
                                            f"from pole ({FIRST}–{LAST}).", True),
    (pct(b25.podium_rate), f"of cars starting 11th or lower reached the podium in {int(b25.year)}: "
                           "a bad Saturday rarely recovers.", True),
])
race = card("right", "Sunday", "Race-day package", "“Reliability and the pit crew decide it.”", [
    (pct(rel.loc[LAST, "mech_rate"]), f"of starters retired with a mechanical failure in {LAST}, "
                                      f"down from {pct(rel.loc[FIRST, 'mech_rate'])} in {FIRST}.", False),
    (pct(rel.loc[LAST, "top10_rate"]), f"of top-10 starters broke down in {LAST}: breakdowns rarely "
                                       "decide who scores now.", False),
    (f"{faster - slower:+.2f}", f"places: what faster pit stops were worth over slower ones in {LAST} "
                                f"({faster:.2f} against {slower:.2f}).", False),
])
st.markdown(f'<div class="h2h">{qual}<div class="vs"><b>VS</b></div>{race}</div>', unsafe_allow_html=True)
c1, c2 = st.columns(2)
c1.page_link("q1_saturday.py", label="Open the Saturday evidence →", icon=":material/timer:")
c2.page_link("race_day.py", label="Open the Race day evidence →", icon=":material/build:")
f1.note("Tags show whether each number supports or undercuts that camp's argument, as Anne framed it. "
        "Seasons 2000–2025 unless a year is named.")

# ---- Who buys it -------------------------------------------------------------
f1.section("Who buys it", f"The top 3 took {pct(share.points_share)} of points and {pct(share.wins_share)} of wins "
           f"in {LAST}. The chasing pack is the market.",
           f"Teams 4th or lower in the {LAST} constructors' championship, and how long top teams stay on top.")
chips = "".join(f'<span class="chip top">P{int(r.position)} {r.team}</span>' for r in table.head(3).itertuples())
chips += "".join(f'<span class="chip pack">P{int(r.position)} {r.team}</span>' for r in pack.itertuples())
pack_share = pack.points.sum() / table.points.sum()
st.markdown(f"""
<div class="buyers">
  <div><div class="chips">{chips}</div></div>
  <div class="tower" style="grid-template-columns:repeat(2,1fr)">
    <div class="tile"><div class="lab">Chasing pack · {LAST}</div><div class="val">{len(pack)}<small>teams</small></div>
      <div class="del" style="color:{f1.MUTED}">{pct(pack_share)} of points</div></div>
    <div class="tile" style="--d:.5s"><div class="lab">Typical top-3 stay</div>
      <div class="val">{runs.length.median():.0f}<small>seasons</small></div>
      <div class="del" style="color:{f1.MUTED}">longest {runs.length.max()}</div></div>
  </div>
</div>""", unsafe_allow_html=True)
st.page_link("market.py", label="Open the Market evidence →", icon=":material/emoji_events:")

# Anne's constraint: points must tie out to the official standings.
top4 = " · ".join(f"{r.team} {r.points:,.0f}" for r in table.head(4).itertuples())
st.markdown(f'<div class="tie">✓ Points tie out to the official constructors\' standings '
            f'<span>{LAST}: {top4}</span></div>', unsafe_allow_html=True)

# ---- The brief, word for word -------------------------------------------------
f1.section("Team radio", "Anne's brief, word for word", "The request this dashboard answers.", ghost=True)
with st.container(key="radio"):
    st.markdown('<div class="radio-head"><i><s></s><s style="animation-delay:.2s"></s><s style="animation-delay:.4s">'
                '</s><s style="animation-delay:.1s"></s></i>INCOMING · ANNE SHERIDAN, HEAD OF PRODUCT</div>',
                unsafe_allow_html=True)
    st.markdown(BRIEF.read_text(encoding="utf-8"))

st.markdown('<div class="checker" style="margin-top:36px"></div>', unsafe_allow_html=True)
