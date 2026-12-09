"""Cover: Anne's decision, head to head. Evidence from every screen, the brief word for word.

Part of the sandbox app: run  sandbox/app.py  (see its docstring). Sandbox only.
"""

import html
import sys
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
        "fit": m.package_fit(m.team_race_profile(_e, last), m.team_pit_stops(_e, last, last))[0],
    }


ev = evidence(get_engine(), FIRST, LAST, RD_FIRST)
pole, slots, back, rel = ev["pole"], ev["slots"], ev["back"], ev["rel"]
pl, share, table, runs = ev["places"], ev["share"], ev["standings"], ev["runs"]
p25, b25 = pole.iloc[-1], back.iloc[-1]
faster, slower = pl.loc["Faster", "avg_gained"], pl.loc["Slower", "avg_gained"]
pack = table[table.position >= 4]

f1.header("Gridline Motorsport · 2027 product review", "The ", "call",
          "One budget, two packages. <b>Qualifying package</b> or <b>race-day package</b>: here's what the data says about each "
          "camp's case, in place of anecdotes and favourite races.")

# The database's name, and one small link to Anne's brief (word for word on its own page).
# One row as wide as the cards: the source on the left edge, the brief link on the right edge.
with st.container(horizontal=True, horizontal_alignment="distribute", vertical_alignment="center", key="source_row"):
    st.caption(f"Data from the [`gridline`](https://datalake.databasevoyager.com/gridline/) database · "
               f"seasons **{FIRST}–{LAST}**, set on any page", width="content")
    st.page_link(str(Path(__file__).with_name("brief.py")), label="Anne's brief →", width="content")


def card(side, day, name, camp, rows):
    """A package card: each row is the number, a short label and one quiet line with its comparison.
    The full sentence shows on hover."""
    body = "".join(
        f'<div class="ev" title="{html.escape(r["full"])}"><div class="big">{r["big"]}</div><div>'
        f'<div class="lab2">{r["label"]}</div><div class="det">{r["detail"]}</div></div></div>' for r in rows)
    return (f'<div class="pkg {side}"><div class="day">{day}</div><div class="name">{name}</div>'
            f'<div class="camp">{camp}</div>{body}</div>')


# Same example as the Qualifying page's calculator default: a P8 team gaining 3 places.
pod8, pod5 = slots.loc[8, "podium_rate"], slots.loc[5, "podium_rate"]
# Each row's "up" is worked out from its own numbers: True = the number backs that camp's claim.
even_podium = 3 / 20  # a podium place is 3 of ~20 starters, so a lottery would give 15%
mech0, mech1 = rel.loc[RD_FIRST, "mech_rate"], rel.loc[LAST, "mech_rate"]
top0, top1 = rel.loc[RD_FIRST, "top10_rate"], rel.loc[LAST, "top10_rate"]
avg_first, gain = pole.rate.mean(), faster - slower
y_q, y_b = int(p25.year), int(b25.year)
qual_rows = [
    dict(big=pct(p25.rate), label="Races won from the front", detail=f"{y_q} · average {pct(avg_first)}",
         full=f"{pct(p25.rate)} of races were won by the car starting first in {y_q} "
              f"(average {pct(avg_first)} since {FIRST}).", up=p25.rate > avg_first),
    dict(big=f"+{(pod5 - pod8) * 100:.1f}<small>pts</small>", label="Podium chance from gaining 3 grid places",
         detail=f"8th → 5th on the grid: {pct(pod8)} → {pct(pod5)}",
         full=f"+{(pod5 - pod8) * 100:.1f} percentage points of podium chance from gaining 3 grid places, P8 to P5 "
              f"({pct(pod8)} → {pct(pod5)}, {FIRST}–{LAST}).", up=pod5 > pod8),
    dict(big=pct(b25.podium_rate), label="Podiums from 11th or lower",
         detail=f"{y_b} · a lottery would give {pct(even_podium)}",
         full=f"{pct(b25.podium_rate)} of cars starting 11th or lower reached the podium in {y_b}, against an even "
              f"chance of {pct(even_podium)}: a bad Saturday rarely recovers.", up=b25.podium_rate < even_podium),
]
race_rows = [
    dict(big=pct(mech1), label="Cars that broke down", detail=f"{LAST} · was {pct(mech0)} in {RD_FIRST}",
         full=f"{pct(mech1)} of starters retired with a mechanical failure in {LAST}, "
              f"{'down' if mech1 < mech0 else 'up'} from {pct(mech0)} in {RD_FIRST}.", up=mech1 >= mech0),
    dict(big=pct(top1), label="Top-10 starters that broke down", detail=f"{LAST} · was {pct(top0)} in {RD_FIRST}",
         full=f"{pct(top1)} of top-10 starters broke down in {LAST}, against {pct(top0)} in {RD_FIRST}: "
              "breakdowns rarely decide who scores now.", up=top1 >= top0),
    dict(big=f"{gain:+.2f}<small>places</small>", label="Places gained from faster pit stops",
         detail=f"{faster:.2f} vs {slower:.2f} · half a place would matter",
         full=f"{gain:+.2f} places: what faster pit stops were worth over slower ones, {RD_FIRST}–{LAST} "
              f"({faster:.2f} against {slower:.2f}).", up=gain >= 0.5),
]
qual = card("left", "Saturday", "Qualifying package", "“Saturday is everything.”", qual_rows)
race = card("right", "Sunday", "Race-day package", "“Reliability and the pit crew decide it.”", race_rows)
st.markdown(f'<div class="h2h">{qual}<div class="vs"><b>VS</b></div>{race}</div>', unsafe_allow_html=True)
# Each link starts at its own card's left edge (same grid as the cards: 1fr 64px 1fr, see f1_style).
with st.container(horizontal=True, key="evidence_links"):
    st.page_link(str(Path(__file__).with_name("q1_saturday.py")), label="Open the Qualifying package evidence →",
                 icon=":material/timer:", width="content")
    st.page_link(str(Path(__file__).with_name("race_day.py")), label="Open the Race-day package evidence →",
                 icon=":material/build:", width="content")

# Verdict: a scoreboard of the flags above, one side under each card, so it follows the numbers.
# Anne decides on 14 Dec; we still say which package we would build.
q_up = sum(r["up"] for r in qual_rows)
r_up = sum(r["up"] for r in race_rows)
# Anne builds one package: for each, which chasing-pack teams look like buyers (Market's "Who would buy").
fit = pack[["constructor_id", "team"]].merge(ev["fit"], on="constructor_id", how="left")
buy_q = fit.loc[fit.qualifying.fillna(False), "team"].tolist()
buy_r = fit.loc[fit.race_day.fillna(False), "team"].tolist()


def recommendation():
    """The package with more of its numbers backing it; likely buyers break a tie."""
    q = (q_up, len(buy_q), len(qual_rows), "Qualifying")
    r = (r_up, len(buy_r), len(race_rows), "Race-day")
    if q[:2] == r[:2]:
        return "Our recommendation: the numbers do not separate the two packages. Anne decides on 14 Dec."
    (wn, wb, wof, win), (ln, lb, lof, lose) = (q, r) if q[:2] > r[:2] else (r, q)
    return (f"<b>Our recommendation: build the {win} package.</b> {wn} of {wof} of its numbers back it "
            f"(the {lose} package: {ln} of {lof}), and {wb} of {len(pack)} chasing teams look like "
            f"buyers (against {lb}). Anne decides on 14 Dec.")


def side(name, n, of):
    return (f'<div class="vside"><div class="vname">{name}</div>'
            f'<div class="vscore"><b>{n}</b><small>of {of}</small></div>'
            f'<div class="vsub">numbers back its case</div></div>')


st.markdown(f'<div class="verdict"><span>The evidence so far</span>'
            f'<div class="vgrid">{side("Qualifying package", q_up, len(qual_rows))}<div></div>'
            f'{side("Race-day package", r_up, len(race_rows))}</div>'
            f'<div class="vcall">{recommendation()}</div></div>', unsafe_allow_html=True)
with st.expander("How the count works"):
    st.markdown("A number counts for its package when it supports that camp's claim. Qualifying is backed when "
                "starting first wins more often than average, more grid places mean more podiums, and the back of "
                "the grid reaches the podium less than the 15% a lottery would give. Race day is backed when "
                f"breakdowns have not fallen since {RD_FIRST} and faster stops are worth at least half a place. "
                f"Seasons {FIRST}–{LAST} unless a year is named"
                + (f" (race day from {RD_FIRST}, when pit stop records begin)." if RD_FIRST > FIRST else "."))

# ---- Who buys it -------------------------------------------------------------
pack_share = pack.points.sum() / table.points.sum()
# Same format as the Market page: a median can end in .5, so keep the half.
median_run = "<small>".join(charts.fmt(runs.length.median(), "seasons").split(" ")) + "</small>"
f1.section("Who buys it", "The chasing pack is the market",
           f"The top 3 took {pct(share.points_share)} of points and {pct(share.wins_share)} of wins in {LAST}. "
           f"The {len(pack)} teams behind them are who Gridline sells to.")


def buyers(name, teams, of):
    chips = "".join(f'<span class="chip pack">{t}</span>' for t in teams) or '<span class="vsub">None</span>'
    return (f'<div class="vside"><div class="vname">{name}</div>'
            f'<div class="vscore"><b>{len(teams)}</b><small>of {of}</small></div>'
            f'<div class="vsub">chasing teams look like buyers</div><div class="chips">{chips}</div></div>')


st.markdown(f'<div class="verdict"><span>Likely buyers · {LAST} chasing pack</span>'
            f'<div class="vgrid">{buyers("If you build qualifying", buy_q, len(pack))}<div></div>'
            f'{buyers("If you build race day", buy_r, len(pack))}</div>'
            f'<div class="vgrid vfoot">'
            f'<div class="mini"><div class="lab">Chasing pack · {LAST}</div><div class="val">{len(pack)}<small>teams</small>'
            f'</div><div class="sub">{pct(pack_share)} of points</div></div><div></div>'
            f'<div class="mini"><div class="lab">Typical top-3 stay</div><div class="val">{median_run}</div>'
            f'<div class="sub">longest {runs.length.max()}: the same few teams hold the top for years</div></div>'
            f'</div></div>', unsafe_allow_html=True)
with st.expander("How we spot likely buyers"):
    st.markdown("A likely buyer of the qualifying package: the team's cars gain places in races, so where they start "
                "holds them back. A likely buyer of the race-day package: the team breaks down more often than the "
                "field. Anne builds one package; a team that fits both would buy either. Chasing pack: teams 4th or "
                f"lower in the {LAST} constructors' championship. Signals for the sales pitch; the call stays Anne's.")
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
