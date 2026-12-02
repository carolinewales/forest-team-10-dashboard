# Roadmap

Phases in critical-path order: each one needs the one before it. Every task
is a GitHub Issue small enough to finish in one fresh session, with its
acceptance criteria and the tests that prove it.

| Phase | Goal | Issues |
|---|---|---|
| 1. Data connection | The app reads the team's database, locally and on Community Cloud | #5 |
| 2. Data layer | Every metric in the spec has a tested function in `dashboard/metrics.py` | #6, #7, #8, #9, #10, #11, #12, #13, #14 |
| 3. Views | Each stakeholder question has a screen section that answers it, built as `design.md` draws it | #15, #16, #17, #18, #19 |
| 4. Filters | The interactions the spec lists work, and the numbers still reconcile | #20, #21, #22 |
| 5. Polish and deploy | The app follows every rule in `design.md`; `mockup.py` is gone; the live app link is in the README | #23, #24 |
| 6. Make it yours | The team makes the dashboard its own, starting from a cover page; every test still passes. | #25 |

## Critical path

Each Issue below waits for the ones it lists to merge.

- **#5** (connection) blocks every data-layer Issue: #6, #7, #8, #9, #10, #12, #14.
- **Data layer to screens:** #6, #7, #8 block #15 (Saturday); #9 and #15 block #16 (Reliability); #10 blocks #11, and #10, #11, #16 block #17 (Pit crew); #12 blocks #13, and #12, #13, #15 block #18 (Market share and chasing pack); #14 and #18 block #19 (Market runs).
- **Screens to filters:** #15 blocks #20; #17 blocks #21; #19 blocks #22.
- **Filters to finish:** #20, #21, #22 block #23 (style check, mockup removed); #23 blocks #24 (final deploy); #23 and #24 block #25 (Make it yours).

Longest chain (9 Issues): #5 → #6 → #15 → #16 → #17 → #21 → #23 → #24 → #25. The screens run in the order Saturday → Race day → Market, because each later screen reuses the first one's layout.

---

## Dashboard review

When the dashboard is finished, a Pitch Lead (or the Pitch Lead side-quest holder) runs the final review. Each fix
becomes a GitHub Issue labeled `phase-1` through `phase-6`, for the phase it
belongs to, and each review adds one line below.

<Filled in by /dashkit:review-dashboard: one line per review, "- YYYY-MM-DD: fixes in #n, #n".>
