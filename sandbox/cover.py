"""Cover: Anne's decision, head to head. Evidence from every screen, the brief word for word.

Part of the sandbox app: run  sandbox/app.py  (see its docstring). Sandbox only.
"""

import sys
from datetime import date
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).parent)]

import streamlit as st  # noqa: E402

from dashboard import charts, metrics as m  # noqa: E402
from dashboard.db import get_engine  # noqa: E402
import f1_style as f1  # noqa: E402
from f1_style import pct  # noqa: E402
import q1_data as q1  # noqa: E402
import q2_q4_data as q  # noqa: E402

f1.setup(flyby=True)
REVIEW = date(2026, 12, 14)
FIRST, LAST = st.session_state.get("seasons", (2000, 2025))  # the range last chosen on any page's slider
RD_FIRST = max(FIRST, 1994)  # race-day evidence starts with the pit stop records, as on the Race-day page


@st.cache_data(ttl="1d")  # sandbox: race history is fixed, so keep answers a day (team app keeps 600 s)
def evidence(_e, first, last, rd_first):
    ss = q1.load_slot_season(_e)
    standings = q.load_standings(_e)
    return {
        "pole": q1.pole_win(_e, first, last),
        "slots": q1.by_slot(_e, ss, first, last).set_index("slot"),
        "back": q1.back_of_grid(_e, first, last),
        "rel": q.load_reliability(_e).set_index("year"),
        "places": q.places_summary(q.load_places(_e), rd_first, last).set_index("grp"),  # same span as Race-day page
        "share": q.top3_share(_e, last, last).iloc[0],
        "standings": standings[standings.year == last].dropna(subset=["position"]).sort_values("position"),
        "runs": q.runs_overlapping(q.top3_runs(standings), first, last),
        "tie": m.points_tie_out(_e, last, last),
    }


ev = evidence(get_engine(), FIRST, LAST, RD_FIRST)
pole, slots, back, rel = ev["pole"], ev["slots"], ev["back"], ev["rel"]
pl, share, table, runs = ev["places"], ev["share"], ev["standings"], ev["runs"]
p25, b25 = pole.iloc[-1], back.iloc[-1]
faster, slower = pl.loc["Faster", "avg_gained"], pl.loc["Slower", "avg_gained"]
pack = table[table.position >= 4]

days = (REVIEW - date.today()).days
f1.header("Gridline Motorsport · 2027 product review", "The ", "call",
          "One budget, two packages. <b>Qualifying package</b> or <b>race-day package</b>: here's what the data says about each "
          "camp's case, in place of anecdotes and favourite races.")
st.markdown(f'<div class="countdown"><b>{max(days, 0)}</b><span>days to the product review · 14 Dec</span></div>'
            if days >= 0 else '<div class="countdown"><span>Product review: 14 Dec</span></div>',
            unsafe_allow_html=True)

# The database's name, and one small link to Anne's brief (word for word on its own page).
src, link = st.columns([3, 1])
src.caption(f"Data from the [`gridline`](https://datalake.databasevoyager.com/gridline/) database · "
            f"seasons **{FIRST}–{LAST}**, set with the Seasons slider on any page")
link.page_link(str(Path(__file__).with_name("brief.py")), label="Anne's brief →")


def card(side, day, name, camp, rows):
    body = "".join(
        f'<div class="ev"><div class="big">{big}</div><div><div class="txt">{txt}</div></div></div>'
        for big, txt, _ in rows)
    return (f'<div class="pkg {side}"><div class="day">{day}</div><div class="name">{name}</div>'
            f'<div class="camp">{camp}</div>{body}</div>')


# Same example as the Qualifying page's calculator default: a P8 team gaining 3 places.
pod8, pod5 = slots.loc[8, "podium_rate"], slots.loc[5, "podium_rate"]
# Each row's flag is worked out from its own numbers: True = the number backs that camp's claim.
even_podium = 3 / 20  # a podium place is 3 of ~20 starters, so an even chance is 15%
mech0, mech1 = rel.loc[RD_FIRST, "mech_rate"], rel.loc[LAST, "mech_rate"]
top0, top1 = rel.loc[RD_FIRST, "top10_rate"], rel.loc[LAST, "top10_rate"]
qual_rows = [
    (pct(p25.rate), f"of races were won by the car starting first in {int(p25.year)} "
                    f"(average {pct(pole.rate.mean())} since {FIRST}).", p25.rate > pole.rate.mean()),
    (f"+{(pod5 - pod8) * 100:.1f}", f"percentage points of podium chance from gaining 3 grid places, P8 to P5 "
                                    f"({pct(pod8)} → {pct(pod5)}, {FIRST}–{LAST}).", pod5 > pod8),
    (pct(b25.podium_rate), f"of cars starting 11th or lower reached the podium in {int(b25.year)}, against an even "
                           f"chance of {pct(even_podium)}: a bad Saturday rarely recovers.",
     b25.podium_rate < even_podium),
]
race_rows = [
    (pct(mech1), f"of starters retired with a mechanical failure in {LAST}, "
                 f"{'down' if mech1 < mech0 else 'up'} from {pct(mech0)} in {RD_FIRST}.", mech1 >= mech0),
    (pct(top1), f"of top-10 starters broke down in {LAST}, against {pct(top0)} in {RD_FIRST}: "
                "breakdowns rarely decide who scores now.", top1 >= top0),
    (f"{faster - slower:+.2f}", f"places: what faster pit stops were worth over slower ones, {RD_FIRST}–{LAST} "
                                f"({faster:.2f} against {slower:.2f}).", faster - slower >= 0.5),
]
qual = card("left", "Saturday", "Qualifying package", "“Saturday is everything.”", qual_rows)
race = card("right", "Sunday", "Race-day package", "“Reliability and the pit crew decide it.”", race_rows)
st.markdown(f'<div class="h2h">{qual}<div class="vs"><b>VS</b></div>{race}</div>', unsafe_allow_html=True)
c1, c2 = st.columns(2)
c1.page_link(str(Path(__file__).with_name("q1_saturday.py")), label="Open the Qualifying package evidence →", icon=":material/timer:")
c2.page_link(str(Path(__file__).with_name("race_day.py")), label="Open the Race-day package evidence →", icon=":material/build:")

# Verdict: a count of the flags above, so it follows the numbers. The decision stays Anne's.
q_up = sum(up for *_, up in qual_rows)
r_down = sum(not up for *_, up in race_rows)
st.markdown(f'<div class="verdict"><span>The evidence so far</span>'
            f'<b>{q_up} of {len(qual_rows)}</b> numbers back the qualifying package · '
            f'<b>{r_down} of {len(race_rows)}</b> undercut the race-day package. '
            f'The call is Anne\'s on 14 Dec.</div>', unsafe_allow_html=True)
f1.note("The count follows the numbers. Qualifying is backed when starting first wins more often than average, more grid places mean "
        "more podiums, and the back of the grid reaches the podium less than an even 15% chance. Race day is "
        f"backed when breakdowns have not fallen since {RD_FIRST} and faster stops are worth at least half a place. "
        f"Seasons {FIRST}–{LAST} unless a year is named"
        + (f" (race day from {RD_FIRST}, when pit stop records begin)." if RD_FIRST > FIRST else "."))

# ---- Who buys it -------------------------------------------------------------
f1.section("Who buys it", f"The top 3 took {pct(share.points_share)} of points and {pct(share.wins_share)} of wins "
           f"in {LAST}. The chasing pack is the market.",
           f"Teams 4th or lower in the {LAST} constructors' championship, and how long top teams stay on top.")
chips = "".join(f'<span class="chip top">P{int(r.position)} {r.team}</span>' for r in table.head(3).itertuples())
chips += "".join(f'<span class="chip pack">P{int(r.position)} {r.team}</span>' for r in pack.itertuples())
pack_share = pack.points.sum() / table.points.sum()
# Same format as the Market page: a median can end in .5, so keep the half.
median_run = "<small>".join(charts.fmt(runs.length.median(), "seasons").split(" ")) + "</small>"
st.markdown(f"""
<div class="buyers">
  <div><div class="chips">{chips}</div></div>
  <div class="tower" style="grid-template-columns:repeat(2,1fr)">
    <div class="tile"><div class="lab">Chasing pack · {LAST}</div><div class="val">{len(pack)}<small>teams</small></div>
      <div class="del" style="color:{f1.MUTED}">{pct(pack_share)} of points</div></div>
    <div class="tile" style="--d:.5s"><div class="lab">Typical top-3 stay</div>
      <div class="val">{median_run}</div>
      <div class="del" style="color:{f1.MUTED}">longest {runs.length.max()}</div></div>
  </div>
</div>""", unsafe_allow_html=True)
st.page_link(str(Path(__file__).with_name("market.py")), label="Open the Market evidence →", icon=":material/emoji_events:")

# Anne's constraint: points must tie out to the official standings.
top4 = " · ".join(f"{r.team} {r.points:,.0f}" for r in table.head(4).itertuples())
tie = ev["tie"]
n_ok = int((tie.difference == 0).sum())
f1.tie("Points tie out to the official constructors' standings" if n_ok == len(tie)
       else "Points shown are the official constructors' standings",
       f"{LAST}: {n_ok} of {len(tie)} teams add up race by race · {top4}", warn=n_ok < len(tie))

st.markdown('<div class="checker" style="margin-top:36px"></div>', unsafe_allow_html=True)
st.caption(f"Background video: 2021 Russian Grand Prix, cars leaving the grid. "
           f"[rubin16, CC BY-SA 4.0, via Wikimedia Commons]({f1.FLYBY_PAGE})")
