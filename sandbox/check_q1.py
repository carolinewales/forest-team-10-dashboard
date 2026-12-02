"""Self-check: sandbox numbers equal the spec's acceptance figures (AC-1 to AC-4).

Run from the repo root: python sandbox/check_q1.py
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).parent)]

from dashboard.db import engine_from_secrets  # noqa: E402
import q1_data as q  # noqa: E402

e = engine_from_secrets()
ss = q.load_slot_season(e)

pw = q.pole_win(e, 2025, 2025).iloc[0]
assert (pw.wins, pw.races) == (16, 24), pw  # AC-1

s = q.by_slot(e, ss, 2025, 2025).set_index("slot")
assert (s.loc[1, "starters"], round(s.loc[1, "avg_finish"], 2), s.loc[1, "wins"], s.loc[1, "podiums"]) == (24, 1.65, 16, 20)  # AC-2
assert (s.loc[20, "starters"], round(s.loc[20, "avg_finish"], 2), s.loc[20, "wins"]) == (9, 15.0, 0)  # AC-3

b = q.back_of_grid(ss, 2025, 2025).iloc[0]
assert (b.scorers, b.podiums, b.starters) == (48, 2, 214), b  # AC-4

g = q.load_finish_grid(e, 2025, 2025)
assert abs(g.groupby("slot")["share"].sum() - 1).max() < 1e-9
assert g.query("slot == 1")["n"].sum() == 24

# Track types add up to the team's pole-win totals, season range 2000-2025.
t = q.pole_win_by_type(e, 2000, 2025)
team = q.pole_win(e, 2000, 2025)
assert (t.races.sum(), t.wins.sum()) == (team.races.sum(), team.wins.sum()), (t, team)
assert set(t.circuit_type) <= {"STREET", "ROAD", "RACE"}, t

# Comeback finder agrees with 1c (AC-4: 48 scorers, 2 podiums from P11+ in 2025) and 1b's win counts.
cb = q.load_comebacks(e, 2025, 2025)
assert len(q.comebacks(cb, 11, "Points")) == 48 and len(q.comebacks(cb, 11, "Podium")) == 2
cb_all = q.load_comebacks(e, 2000, 2025)
wins_back = q.by_slot(e, ss, 2000, 2025).query("slot >= 11")["wins"].sum()
wins_back += ss[ss.year.between(2000, 2025) & (ss.slot > 20)]["wins"].sum()
assert len(q.comebacks(cb_all, 11, "Win")) == wins_back, wins_back

print("All Q1 checks pass (AC-1 to AC-4, plus track types and comeback finder).")
