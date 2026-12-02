# Roadmap

Phases in critical-path order: each one needs the one before it. Every task
is a GitHub Issue small enough to finish in one fresh session, with its
acceptance criteria and the tests that prove it.

| Phase | Goal | Issues |
|---|---|---|
| 1. Data connection | The app reads the team's database, locally and on Community Cloud | |
| 2. Data layer | Every metric in the spec has a tested function in `dashboard/metrics.py` | |
| 3. Views | Each stakeholder question has a screen section that answers it, built as `design.md` draws it | |
| 4. Filters | The interactions the spec lists work, and the numbers still reconcile | |
| 5. Polish and deploy | The app follows every rule in `design.md`; `mockup.py` is gone; the live app link is in the README | |
| 6. Make it yours | The team makes the dashboard its own, starting from a cover page; every test still passes. | |

## Critical path

<Which Issues block which; filled in from the spec.>

---

## Dashboard review

When the dashboard is finished, a Pitch Lead (or the Pitch Lead side-quest holder) runs the final review. Each fix
becomes a GitHub Issue labeled `phase-1` through `phase-6`, for the phase it
belongs to, and each review adds one line below.

<Filled in by /dashkit:review-dashboard: one line per review, "- YYYY-MM-DD: fixes in #n, #n".>

---

## Task draft

| Task | Phase | Title | AC IDs / task criteria | Tests that prove it | Depends on | Assignee | Issue |
|---|---|---|---|---|---|---|---|
| T1 | 1 | Database connection and placeholder page online | The app reads the database locally and on Community Cloud | Tests: none new; the full suite stays green | none | AidenKranz | #5 |
| T2 | 2 | Pole-win rate | AC-1 | `test_ac1_pole_win_rate_reconciles`, `test_ac1_pole_win_rate_2025` | T1 | AidenKranz | #6 |
| T3 | 2 | Results by starting position | AC-2, AC-3 | `test_ac2_grid_slot_reconciles`, `test_ac2_grid_slot_one_2025`, `test_ac3_grid_slot_twenty_2025` | T1 | mejiba26 | #7 |
| T4 | 2 | Back-of-grid points and podium rates | AC-4 | `test_ac4_back_of_grid_reconciles`, `test_ac4_back_of_grid_rates_2025` | T1 | AidenKranz | #8 |
| T5 | 2 | Mechanical retirement rates | AC-6, AC-7, AC-8 | `test_ac6_mechanical_rate_reconciles`, `test_ac6_mechanical_rate_values`, `test_ac7_non_mechanical_excluded`, `test_ac8_top10_rate_reconciles`, `test_ac8_top10_rate_2025` | T1 | mejiba26 | #9 |
| T6 | 2 | Team pit-stop times against championship position | AC-9, AC-10 | `test_ac9_team_median_stop_reconciles`, `test_ac9_team_median_stop_2025`, `test_ac10_long_stops_excluded` | T1 | AidenKranz | #10 |
| T7 | 2 | Places gained, faster against slower stops | AC-10, AC-11 | `test_ac10_long_stops_excluded_from_places`, `test_ac11_places_gained_reconciles`, `test_ac11_places_gained_2025` | T6 | mejiba26 | #11 |
| T8 | 2 | Top-3 share of points and wins | AC-13, AC-14, AC-16 | `test_ac13_top3_share_reconciles`, `test_ac13_top3_share_2025`, `test_ac14_share_range`, `test_ac16_points_match_official_standings` | T1 | HaoranZhang01 | #12 |
| T9 | 2 | Chasing pack and gap to 3rd | AC-15, AC-16 | `test_ac15_chasing_pack_reconciles`, `test_ac15_chasing_pack_2025`, `test_ac16_chasing_points_official` | T8 | mejiba26 | #13 |
| T10 | 2 | Top-3 runs and run lengths | AC-17, AC-18 | `test_ac17_runs_reconcile`, `test_ac17_ferrari_and_red_bull_runs`, `test_ac18_run_summary_reconciles`, `test_ac18_run_summary_values` | T1 | carolinewales | #14 |
| T11 | 3 | Saturday screen | AC-1, AC-2, AC-3, AC-4 | `test_ac1_saturday_screen`, `test_ac2_saturday_screen`, `test_ac3_saturday_screen`, `test_ac4_saturday_screen` | T2, T3, T4 | brindaladdha1 | #15 |
| T12 | 3 | Race day screen: reliability section | AC-6, AC-8 | `test_ac6_reliability_screen`, `test_ac8_reliability_screen` | T5, T11 | HaoranZhang01 | #16 |
| T13 | 3 | Race day screen: pit crew section | AC-9, AC-11 | `test_ac9_pit_crew_screen`, `test_ac11_pit_crew_screen` | T6, T7, T12 | brindaladdha1 | #17 |
| T14 | 3 | Market screen: top-3 share and chasing pack | AC-13, AC-15, AC-16 | `test_ac13_market_screen`, `test_ac15_market_screen`, `test_ac16_market_screen` | T8, T9, T11 | HaoranZhang01 | #18 |
| T15 | 3 | Market screen: top-3 runs | AC-17, AC-18 | `test_ac17_market_screen`, `test_ac18_market_screen` | T10, T14 | HaoranZhang01 | #19 |
| T16 | 4 | Saturday season slider | AC-1, AC-2, AC-3, AC-4, AC-5 | `test_ac5_saturday_slider`, `test_ac1_to_ac4_saturday_2025_filtered` | T11 | brindaladdha1 | #20 |
| T17 | 4 | Race day season slider | AC-6, AC-8, AC-9, AC-11, AC-12 | `test_ac12_race_day_slider`, `test_ac6_ac8_reliability_filtered`, `test_ac9_ac11_pit_crew_filtered` | T13 | carolinewales | #21 |
| T18 | 4 | Market season slider and chasing-pack season picker | AC-14, AC-15, AC-18, AC-19 | `test_ac19_market_filter_defaults`, `test_ac14_market_filtered`, `test_ac15_chasing_pack_picker`, `test_ac18_market_filtered` | T15 | carolinewales | #22 |
| T19 | 5 | Style check and remove the mockup | Every style rule in `design.md` holds; `mockup.py` is deleted | Tests: none new; the full suite stays green | T16, T17, T18 | brindaladdha1 | #23 |
| T20 | 5 | Final deploy and live link | The README's live link opens the app | Tests: none new; the full suite stays green | T19 | carolinewales | #24 |
| T21 | 6 | Make it yours | `## Make it yours` in `design.md` on `main` says what the team made its own; the app opens on a cover page with the database's name and the stakeholder brief, word for word; the full suite passes | Any new number on screen gets a reconciliation test; the full suite stays green | T19, T20 | HaoranZhang01 | #25 |
