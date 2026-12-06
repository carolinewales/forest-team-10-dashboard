# Sandbox: F1-styled prototype

A design prototype of the whole dashboard (The Call cover, Qualifying package, Race-day package,
Market), kept on the `q1-sandbox` branch and in draft PR #28. Not for merging. As the team's
functions land in `dashboard/metrics.py`, each sandbox section switches from its prototype query
to the team's function, after checking both give the same numbers.

## Run it

```
streamlit run sandbox/app.py --theme.base dark --theme.primaryColor "#E10600" --theme.backgroundColor "#0E0F13" --theme.secondaryBackgroundColor "#16181E" --theme.textColor "#F2F3F5"
```

Number check (run it before sharing, and after every merge of `main`): `python sandbox/verify_numbers.py`.
It recomputes every number on every page with independent SQL and checks the spec's acceptance
figures that `tests/` does not cover. `pytest` does not run it.

## Where each section's numbers come from

| Section | Question | Team task | Source today |
|---|---|---|---|
| Qualifying · Sector 1 | 1a pole-win rate | #6 (merged) | **Team** `metrics.pole_win_rate` |
| Qualifying · Sector 1, track-type line | 1a split by track type | none (sandbox extra) | Sandbox `q1_data` |
| Qualifying · Sector 2, timing sheet, calculator | 1b results by grid slot | #7 (merged, PR #31) | **Team** `metrics.grid_slot_results`; points rate still sandbox (the team function has none) |
| Qualifying · Sector 2 heat map | 1b where each slot finishes | none (sandbox extra) | Sandbox `q1_data` |
| Qualifying · Sector 3 | 1c back-of-grid rates | #8 (merged, PR #35) | **Team** `metrics.back_of_grid_rates` |
| Qualifying · Comeback finder | 1b/1c, the races behind the rates | none (sandbox extra) | Sandbox `q1_data` |
| Race-day · Sector 1 | 2a, 2b mechanical rates | #9 (merged, PR #32) | **Team** `metrics.mechanical_rates` and `metrics.MECHANICAL` |
| Race-day · Sector 2 | 3a team stop times | #10 | Sandbox `q2_q4_data` |
| Race-day · Sector 3 | 3b places gained | #11 | Sandbox `q2_q4_data` |
| Market · Sector 1 | 4a top-3 share | #12 (merged, PR #34) | **Team** `metrics.top3_share` |
| Market · Sector 2 | 4b chasing pack | #13 | Sandbox `q2_q4_data` |
| Market · Sector 3 | 4c, 4d top-3 runs | #14 | Sandbox `q2_q4_data` |

When a task merges: bring `main` into `q1-sandbox`, compare the team function with the sandbox
query for every season, switch the section over, re-run the number check, update this table.
