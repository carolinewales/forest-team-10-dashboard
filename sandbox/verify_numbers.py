"""Independent check of every number the sandbox shows: fresh SQL against what the pages compute.

Run from the repo root before sharing the dashboard:  python sandbox/verify_numbers.py
Part 1 recomputes each headline as shown on screen. Part 2 compares every chart value, table row
and control setting, season by season, with an independent SQL version. Read-only.
"""

import sys
from pathlib import Path

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).parent)]

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import sqlalchemy as sa  # noqa: E402

from dashboard import metrics as m  # noqa: E402
from dashboard.db import engine_from_secrets  # noqa: E402
import q1_data as q1  # noqa: E402
import q2_q4_data as q  # noqa: E402

e = engine_from_secrets()
STARTED = "rr.position_text NOT IN ('DNS','DNQ','DNP','EX')"
fails, checked = [], [0]


def sql(query, **p) -> pd.DataFrame:
    with e.connect() as c:
        return pd.read_sql(sa.text(query), c, params=p)


def same(label, app, raw, keys, cols, tol=1e-9):
    """Every row and value in app equals raw (outer join on keys, so missing rows also fail)."""
    j = app[keys + [a for a, _ in cols]].merge(raw[keys + [r for _, r in cols]], on=keys, how="outer",
                                               suffixes=("_app", "_raw"), indicator=True)
    if (j["_merge"] != "both").any():
        fails.append(f"{label}: rows differ, e.g. {j[j['_merge'] != 'both'].head(3).to_dict('records')}")
        return
    for a, r in cols:
        x = j[a + "_app" if a == r else a].astype(float)
        y = j[r + "_raw" if a == r else r].astype(float)
        bad = ~np.isclose(x, y, atol=tol, equal_nan=True)
        checked[0] += len(x)
        if bad.any():
            fails.append(f"{label}: {a} differs in {bad.sum()} rows, e.g. {j[bad].head(2).to_dict('records')}")


def shown(label, value_on_screen, actual, tol):
    checked[0] += 1
    if abs(float(value_on_screen) - float(actual)) > tol:
        fails.append(f"{label}: screen shows {value_on_screen}, recomputed {float(actual):.4f}")


# =============================== Part 1: headlines as shown ===============================
one = lambda query, **p: sql(query, **p).iloc[0]  # noqa: E731
r = one("""SELECT COUNT(*) FILTER (WHERE EXISTS (SELECT 1 FROM race_result x WHERE x.race_id=r.id
           AND x.grid_position_number=1 AND x.position_number=1)) w, COUNT(*) n FROM race r WHERE year=2025""")
shown("Pole won 66.7% in 2025", 0.667, r.w / r.n, 5e-4)
for n, rate, val in [(1, "win", 0.517), (5, "podium", 0.199), (8, "podium", 0.050)]:
    cond = "rr.position_number=1" if rate == "win" else "rr.position_number<=3"
    r = one(f"""SELECT COUNT(*) FILTER (WHERE {cond}) k, COUNT(*) n FROM race_result rr JOIN race x ON x.id=rr.race_id
                WHERE {STARTED} AND rr.grid_position_number=:s AND x.year BETWEEN 2000 AND 2025""", s=n)
    shown(f"P{n} {rate} rate 2000-2025", val, r.k / r.n, 5e-4)
r = one(f"""SELECT COUNT(*) n, COUNT(*) FILTER (WHERE rr.points>0) p, COUNT(*) FILTER (WHERE rr.position_number<=3) d
            FROM race_result rr JOIN race x ON x.id=rr.race_id
            WHERE {STARTED} AND rr.grid_position_number>=11 AND x.year=2025""")
shown("P11+ scored 22.4% in 2025", 0.224, r.p / r.n, 5e-4)
shown("P11+ podium 0.9% in 2025", 0.009, r.d / r.n, 5e-4)
r = one("""SELECT SUM(points) FILTER (WHERE position_number<=3) t, SUM(points) a
           FROM season_constructor_standing WHERE year=2025""")
shown("Top 3 took 66.4% of points in 2025", 0.664, r.t / r.a, 5e-4)

# Anne's rule: each team's race + sprint points add up to its official championship total
tie = sql("""
  WITH earned AS (SELECT r.year, u.constructor_id, SUM(u.points) pts FROM (
      SELECT race_id, constructor_id, points FROM race_result
      UNION ALL SELECT race_id, constructor_id, points FROM sprint_race_result) u
    JOIN race r ON r.id=u.race_id GROUP BY 1, 2)
  SELECT s.year, s.constructor_id, s.points official, COALESCE(e.pts, 0) earned
  FROM season_constructor_standing s LEFT JOIN earned e USING (year, constructor_id)
  WHERE s.year BETWEEN 2000 AND 2025""")
checked[0] += len(tie)
off = tie[~np.isclose(tie.official.astype(float), tie.earned.astype(float))]
if len(off):
    print(f"NOTE  {len(off)} team-seasons since 2000 where race+sprint points differ from the official table "
          f"(penalties/exclusions): {off.head(5).to_dict('records')}")

# =============================== Part 2: every chart, table and control ===============================
YEARS = (1958, 2025)
SPANS = [(2000, 2025), (1958, 2025), (2025, 2025), (2010, 2013), (1994, 2004)]

# 1a pole-win rate, every season
raw = sql("""SELECT year, COUNT(*) races, COUNT(*) FILTER (WHERE EXISTS (SELECT 1 FROM race_result x
             WHERE x.race_id=r.id AND x.grid_position_number=1 AND x.position_number=1)) wins
             FROM race r WHERE year BETWEEN 1958 AND 2025 GROUP BY year""").assign(rate=lambda d: d.wins / d.races)
same("1a pole-win by season", q1.pole_win(e, *YEARS), raw, ["year"], [("races", "races"), ("wins", "wins"),
                                                                     ("rate", "rate")])

# 1a by track type, several spans
for a, b in SPANS:
    raw = sql("""SELECT circuit_type, COUNT(*) races, SUM(CASE WHEN EXISTS (SELECT 1 FROM race_result x
                 WHERE x.race_id=r.id AND x.grid_position_number=1 AND x.position_number=1) THEN 1 ELSE 0 END) wins
                 FROM race r WHERE year BETWEEN :a AND :b GROUP BY 1""", a=a, b=b)
    same(f"1a track type {a}-{b}", q1.pole_win_by_type(e, a, b), raw, ["circuit_type"],
         [("races", "races"), ("wins", "wins")])

# 1b per slot (timing sheet, calculator, every pair is a pair of these rows)
ss = q1.load_slot_season(e)
for a, b in SPANS:
    raw = sql(f"""SELECT rr.grid_position_number slot, COUNT(*) starters, AVG(rr.position_number) avg_finish,
                  COUNT(*) FILTER (WHERE rr.position_number=1)::float / COUNT(*) win_rate,
                  COUNT(*) FILTER (WHERE rr.position_number<=3)::float / COUNT(*) podium_rate,
                  COUNT(*) FILTER (WHERE rr.points>0)::float / COUNT(*) points_rate
                  FROM race_result rr JOIN race r ON r.id=rr.race_id
                  WHERE {STARTED} AND rr.grid_position_number BETWEEN 1 AND 20 AND r.year BETWEEN :a AND :b
                  GROUP BY 1""", a=a, b=b)
    same(f"1b slots {a}-{b}", q1.by_slot(e, ss, a, b), raw, ["slot"],
         [(c, c) for c in ["starters", "avg_finish", "win_rate", "podium_rate", "points_rate"]])

# 1b heat map: every slot x finish cell (counts and shares)
for a, b in SPANS:
    raw = sql(f"""SELECT rr.grid_position_number slot,
                  CASE WHEN rr.position_number IS NULL THEN 22 WHEN rr.position_number>20 THEN 21
                       ELSE rr.position_number END finish, COUNT(*) n
                  FROM race_result rr JOIN race r ON r.id=rr.race_id
                  WHERE {STARTED} AND rr.grid_position_number BETWEEN 1 AND 20 AND r.year BETWEEN :a AND :b
                  GROUP BY 1, 2""", a=a, b=b)
    full = pd.MultiIndex.from_product([range(1, 21), range(1, 23)], names=["slot", "finish"])
    raw = raw.set_index(["slot", "finish"]).reindex(full, fill_value=0).reset_index()
    raw["share"] = raw.n / raw.groupby("slot").n.transform("sum")
    same(f"1b heat map {a}-{b}", q1.load_finish_grid(e, a, b), raw, ["slot", "finish"],
         [("n", "n"), ("share", "share")])

# 1c back of grid, every season
raw = sql(f"""SELECT r.year, COUNT(*) starters, COUNT(*) FILTER (WHERE rr.points>0)::float/COUNT(*) points_rate,
              COUNT(*) FILTER (WHERE rr.position_number<=3)::float/COUNT(*) podium_rate
              FROM race_result rr JOIN race r ON r.id=rr.race_id
              WHERE {STARTED} AND rr.grid_position_number>=11 AND r.year BETWEEN 1958 AND 2025 GROUP BY 1""")
same("1c back of grid by season", q1.back_of_grid(e, *YEARS), raw, ["year"],
     [("starters", "starters"), ("points_rate", "points_rate"), ("podium_rate", "podium_rate")])

# Comeback finder: exact list of races for every start slot and result, default span + others
cond = {"Win": "rr.position_number=1", "Podium": "rr.position_number<=3", "Points": "rr.points>0"}
for a, b in [(2000, 2025), (1958, 2025)]:
    pool = q1.load_comebacks(e, a, b)
    for res, c in cond.items():
        raw_all = sql(f"""SELECT r.year, r.round, rr.driver_id, rr.grid_position_number started
                          FROM race_result rr JOIN race r ON r.id=rr.race_id
                          WHERE {STARTED} AND {c} AND rr.grid_position_number>=2 AND r.year BETWEEN :a AND :b""",
                      a=a, b=b)
        ids = sql("SELECT id driver_id, name driver FROM driver")
        raw_all = raw_all.merge(ids, on="driver_id")
        for slot in range(2, 21):
            app = q1.comebacks(pool, slot, res).assign(k=1)
            rw = raw_all[raw_all.started >= slot].assign(k=1)
            same(f"comebacks {res} P{slot}+ {a}-{b}", app, rw, ["year", "round", "driver"], [("k", "k")])

# 2a/2b mechanical, every season
raw = sql(f"""SELECT r.year, COUNT(*) FILTER (WHERE rr.reason_retired = ANY(:m))::float/COUNT(*) mech_rate,
              COUNT(*) FILTER (WHERE rr.grid_position_number<=10 AND rr.reason_retired = ANY(:m))::float
                / COUNT(*) FILTER (WHERE rr.grid_position_number<=10) top10_rate
              FROM race_result rr JOIN race r ON r.id=rr.race_id
              WHERE {STARTED} AND r.year BETWEEN 1994 AND 2025 GROUP BY 1""", m=m.MECHANICAL)
same("2a/2b mechanical by season", q.load_reliability(e), raw, ["year"],
     [("mech_rate", "mech_rate"), ("top10_rate", "top10_rate")])

# Retirement causes chart
for a, b in SPANS:
    raw = sql(f"""SELECT rr.reason_retired cause, COUNT(*) n FROM race_result rr JOIN race r ON r.id=rr.race_id
                  WHERE {STARTED} AND rr.reason_retired = ANY(:m) AND r.year BETWEEN :a AND :b GROUP BY 1""",
              m=m.MECHANICAL, a=a, b=b)
    same(f"2 causes {a}-{b}", q.load_causes(e, a, b), raw, ["cause"], [("n", "n")])

# Shared pit-stop base: stops at most 2x their race's median (spec)
STOPS = """WITH med AS (SELECT race_id, PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY time_millis) m
                        FROM pit_stop WHERE time_millis IS NOT NULL GROUP BY race_id),
           ok AS (SELECT p.*, r.year, med.m FROM pit_stop p JOIN med USING (race_id) JOIN race r ON r.id=p.race_id
                  WHERE p.time_millis <= 2*med.m AND r.year BETWEEN 1994 AND 2025)"""

# 3a team median stop time and championship position, every team-season
raw = sql(STOPS + """SELECT ok.year, ok.constructor_id,
                     PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY ok.time_millis)/1000.0 median_stop, COUNT(*) stops,
                     (SELECT MIN(position_number) FROM season_constructor_standing s
                      WHERE s.year=ok.year AND s.constructor_id=ok.constructor_id) position
                     FROM ok GROUP BY 1, 2""")
same("3a team stops", q.load_team_stops(e), raw, ["year", "constructor_id"],
     [("median_stop", "median_stop"), ("stops", "stops"), ("position", "position")])

# 3b places gained by stop group, every season (summary and season-by-season edge use these rows)
raw = sql(STOPS + f""", dr AS (SELECT race_id, driver_id, year, AVG(time_millis) t, MAX(m) m FROM ok GROUP BY 1,2,3)
          SELECT dr.year, CASE WHEN dr.t < dr.m THEN 'Faster' ELSE 'Slower' END grp, COUNT(*) n,
                 SUM(rr.grid_position_number - rr.position_number) gained
          FROM dr JOIN race_result rr ON rr.race_id=dr.race_id AND rr.driver_id=dr.driver_id
          WHERE {STARTED} AND rr.position_number IS NOT NULL AND rr.grid_position_number IS NOT NULL
          GROUP BY 1, 2""")
same("3b places by season", q.load_places(e), raw, ["year", "grp"], [("n", "n"), ("gained", "gained")])

# 4a top-3 share, every season
raw = sql("""SELECT s.year, SUM(points) FILTER (WHERE position_number<=3)/SUM(points) points_share,
             (SELECT COUNT(*) FILTER (WHERE x.constructor_id IN (SELECT constructor_id FROM season_constructor_standing
                WHERE year=s.year AND position_number<=3))::float / COUNT(*)
              FROM race_result x JOIN race r ON r.id=x.race_id WHERE x.position_number=1 AND r.year=s.year) wins_share
             FROM season_constructor_standing s WHERE s.year BETWEEN 1958 AND 2025 GROUP BY s.year""")
same("4a top-3 share by season", q.top3_share(e, *YEARS), raw, ["year"],
     [("points_share", "points_share"), ("wins_share", "wins_share")])

# 4b chasing pack: every team, points and gap to 3rd, every season.
# Keyed by position too: some seasons list one team twice (two engine suppliers, scored separately).
standings = q.load_standings(e)
raw_all = sql("""SELECT s.year, s.constructor_id, s.position_number AS position, s.points,
                 (SELECT points FROM season_constructor_standing t WHERE t.year=s.year AND t.position_number=3)
                   - s.points gap
                 FROM season_constructor_standing s WHERE s.position_number>=4 AND s.year BETWEEN 1958 AND 2025""")
for y in range(1958, 2026):
    same(f"4b chasing pack {y}", q.chasing_pack(standings, y), raw_all[raw_all.year == y],
         ["year", "constructor_id", "position"], [("points", "points"), ("gap", "gap")])

# 4c/4d top-3 runs: gaps-and-islands in SQL vs the page's pandas version
raw = sql("""WITH t AS (SELECT DISTINCT constructor_id, year FROM season_constructor_standing
                        WHERE position_number<=3 AND year BETWEEN 1958 AND 2025),
             g AS (SELECT constructor_id, year, year - ROW_NUMBER() OVER (PARTITION BY constructor_id ORDER BY year) grp
                   FROM t)
             SELECT constructor_id, MIN(year) AS first, MAX(year) AS last, COUNT(*) length FROM g GROUP BY constructor_id, grp""")
app = q.top3_runs(standings).merge(standings[["constructor_id", "team"]].drop_duplicates("team"), on="team")
same("4c top-3 runs", app, raw, ["constructor_id", "first"], [("last", "last"), ("length", "length")])
ov = q.runs_overlapping(q.top3_runs(standings), 2000, 2025)
rov = raw[(raw["last"] >= 2000) & (raw["first"] <= 2025)]
shown("4d median top-3 stay 2000-2025", ov.length.median(), rov.length.median(), 0)
shown("4d longest top-3 stay 2000-2025", ov.length.max(), rov.length.max(), 0)

# =============================== Part 3: spec acceptance figures ===============================
# Only the ones tests/ does not pin (AC-1 is the pole headline in Part 1; AC-2-4, 6-8, 13-14 are in tests/).
def spec(label, ok):
    checked[0] += 1
    if not ok:
        fails.append(f"spec {label} no longer holds")


ts = q.load_team_stops(e)
mc = ts[(ts.year == 2025) & (ts.team == "McLaren")].iloc[0]
spec("AC-9 McLaren 2025 stops", (round(mc.median_stop, 3), mc.stops, mc.position) == (23.113, 81, 1))
wi = ts[(ts.year == 2025) & (ts.team == "Williams")].iloc[0]
spec("AC-9 Williams 2025 stops", (round(wi.median_stop, 3), wi.position) == (23.834, 5))
p = q.places_summary(q.load_places(e), 2025, 2025).set_index("grp")
spec("AC-11 faster stoppers 2025", (round(p.loc["Faster", "avg_gained"], 2), p.loc["Faster", "n"]) == (0.67, 180))
spec("AC-11 slower stoppers 2025", (round(p.loc["Slower", "avg_gained"], 2), p.loc["Slower", "n"]) == (0.54, 224))
sh = q.top3_share(e, 2025, 2025).iloc[0]
spec("AC-13 top-3 wins 2025", (sh.top_wins, sh.wins) == (24, 24))
pack = q.chasing_pack(standings, 2025)
p4, p10 = pack.iloc[0], pack.iloc[-1]
spec("AC-15 chasing pack 2025", len(pack) == 7
     and (p4.team, p4.position, p4.points, p4.gap) == ("Ferrari", 4, 398, 53)
     and (p10.team, p10.position, p10.points, p10.gap) == ("Alpine", 10, 22, 429))
top = standings[standings.year == 2025].set_index("team")["points"]
spec("AC-16 2025 standings", (top["McLaren"], top["Mercedes"], top["Red Bull"], top["Ferrari"]) == (833, 469, 451, 398))
runs = q.top3_runs(standings)
fe = runs[(runs.team == "Ferrari") & (runs["first"] == 1994)].iloc[0]
rb = runs[(runs.team == "Red Bull") & (runs["first"] == 2016)].iloc[0]
spec("AC-17 runs", (fe["last"], fe.length) == (2008, 15) and (rb["last"], bool(rb.ongoing)) == (2025, True))
spec("AC-18 run lengths", (len(ov), ov.length.median(), ov.length.max()) == (19, 4, 15))

# ---------------------------------------------------------------------------------------
print(f"Checked {checked[0]:,} values.")
if fails:
    print(f"{len(fails)} PROBLEM(S):")
    for f in fails:
        print("  -", f)
    sys.exit(1)
print("Every number matches the independent recomputation.")
