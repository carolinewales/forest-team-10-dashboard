"""Self-check: sandbox numbers equal the spec's acceptance figures (AC-1 to AC-4).

Run from the repo root: python sandbox/check_q1.py
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).parent)]

from dashboard.db import engine_from_secrets  # noqa: E402
import q1_data as q  # noqa: E402

e = engine_from_secrets()
ss, races = q.load_slot_season(e), q.load_races(e)

pw = q.pole_win(ss, races, 2025, 2025).iloc[0]
assert (pw.wins, pw.races) == (16, 24), pw  # AC-1

s = q.by_slot(ss, 2025, 2025).set_index("slot")
assert (s.loc[1, "starters"], round(s.loc[1, "avg_finish"], 2), s.loc[1, "wins"], s.loc[1, "podiums"]) == (24, 1.65, 16, 20)  # AC-2
assert (s.loc[20, "starters"], round(s.loc[20, "avg_finish"], 2), s.loc[20, "wins"]) == (9, 15.0, 0)  # AC-3

b = q.back_of_grid(ss, 2025, 2025).iloc[0]
assert (b.scorers, b.podiums, b.starters) == (48, 2, 214), b  # AC-4

g = q.load_finish_grid(e, 2025, 2025)
assert abs(g.groupby("slot")["share"].sum() - 1).max() < 1e-9
assert g.query("slot == 1")["n"].sum() == 24

print("All Q1 checks pass (AC-1 to AC-4).")
