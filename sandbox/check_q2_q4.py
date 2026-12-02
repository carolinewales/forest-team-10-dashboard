"""Self-check: Race day and Market sandbox numbers equal the spec (AC-6 to AC-18).

Run from the repo root: python sandbox/check_q2_q4.py
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).parent)]

from dashboard.db import engine_from_secrets  # noqa: E402
import q2_q4_data as q  # noqa: E402

e = engine_from_secrets()

rel = q.load_reliability(e).set_index("year")
assert (rel.loc[2000, "mech"], rel.loc[2000, "starters"]) == (91, 370), rel.loc[2000]  # AC-6
assert (rel.loc[2025, "mech"], rel.loc[2025, "starters"]) == (15, 476), rel.loc[2025]  # AC-6
assert "Collision" not in q.MECHANICAL and "Puncture" not in q.MECHANICAL  # AC-7
assert (rel.loc[2025, "top10_mech"], rel.loc[2025, "top10"]) == (5, 240), rel.loc[2025]  # AC-8

ts = q.load_team_stops(e)
mc = ts[(ts.year == 2025) & (ts.team == "McLaren")].iloc[0]
assert (round(mc.median_stop, 3), mc.stops, mc.position) == (23.113, 81, 1), mc  # AC-9
wi = ts[(ts.year == 2025) & (ts.team == "Williams")].iloc[0]
assert (round(wi.median_stop, 3), wi.position) == (23.834, 5), wi  # AC-9

p = q.places_summary(q.load_places(e), 2025, 2025).set_index("grp")
assert (round(p.loc["Faster", "avg_gained"], 2), p.loc["Faster", "n"]) == (0.67, 180), p  # AC-11
assert (round(p.loc["Slower", "avg_gained"], 2), p.loc["Slower", "n"]) == (0.54, 224), p  # AC-11

st_, wins = q.load_standings(e), q.load_wins(e)
sh = q.top3_share(st_, wins, 2000, 2025).set_index("year")
assert (sh.loc[2025, "top_points"], sh.loc[2025, "points"]) == (1753, 2640), sh.loc[2025]  # AC-13
assert (sh.loc[2025, "top_wins"], sh.loc[2025, "wins"]) == (24, 24), sh.loc[2025]  # AC-13
assert sh.points_share.idxmin() == 2012 and round(sh.points_share.min(), 3) == 0.613  # AC-14
assert sh.points_share.idxmax() == 2002 and round(sh.points_share.max(), 3) == 0.855  # AC-14

pack = q.chasing_pack(st_, 2025)
assert len(pack) == 7, pack  # AC-15
first, last = pack.iloc[0], pack.iloc[-1]
assert (first.team, first.position, first.points, first.gap) == ("Ferrari", 4, 398, 53), first  # AC-15
assert (last.team, last.position, last.points, last.gap) == ("Alpine", 10, 22, 429), last  # AC-15
top = st_[st_.year == 2025].set_index("team")["points"]
assert (top["McLaren"], top["Mercedes"], top["Red Bull"], top["Ferrari"]) == (833, 469, 451, 398)  # AC-16

runs = q.top3_runs(st_)
fe = runs[(runs.team == "Ferrari") & (runs["first"] == 1994)].iloc[0]
assert (fe["last"], fe.length) == (2008, 15), fe  # AC-17
rb = runs[(runs.team == "Red Bull") & (runs["first"] == 2016)].iloc[0]
assert (rb["last"], bool(rb.ongoing)) == (2025, True), rb  # AC-17
ov = q.runs_overlapping(runs, 2000, 2025)
assert (len(ov), ov.length.median(), ov.length.max()) == (19, 4, 15), ov  # AC-18

print("All Race day and Market checks pass (AC-6 to AC-18).")
