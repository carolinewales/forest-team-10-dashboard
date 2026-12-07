# Design

How the dashboard looks: each screen as drawn, and the style rules every
chart follows. `/dashkit:design` drew the screens from `spec.md` (its mockup
was removed once the real screens existed); `/dashkit:review-dashboard` checks the finished app against this
file. The rules live in code in `dashboard/charts.py` and
`.streamlit/config.toml`; change a rule here and there together. Once the
dashboard is finished, the team makes the look its own in Make it yours
(`/dashkit:make-it-yours`).

---

## Screens

| Question | Chart | Why | Tiles on that screen |
|---|---|---|---|
| **Saturday** | | | Races won from pole · Points rate starting 11th or lower · Podium rate starting 11th or lower (each: latest season in range vs range average) |
| 1a Pole-win share by season | Line (`charts.trend_line`) | Change over time | |
| 1b Grid slot: average finish, win and podium rate | Probability grid (`charts.heat_grid`), then a table (`st.dataframe`) of slots 1–20 in order | The grid shows at a glance how far each slot tends to finish from where it started; the table holds the exact values | |
| 1c Starting 11th or lower: points rate by season | Line (`charts.trend_line`); the podium rate shows as a tile | The podium rate sits near 1%, so its line would lie flat on zero | |
| **Race day** | | | Mechanical retirement rate (latest vs first season in range) · Top-10 starters' mechanical rate (vs range average) · Places gained, faster vs slower stoppers |
| 2a Mechanical retirement rate by season | Line (`charts.trend_line`) | Change over time | |
| 2b Same rate for top-10 starters | Line (`charts.trend_line`), beside 2a | Same scale, easy to compare | |
| 3a Team median stop vs championship position | Scatter (`charts.scatter`), one dot per team-season | Two measures against each other: does a faster crew go with a higher finish? | |
| 3b Places gained: faster vs slower stoppers | Ranked bar, two bars (`charts.ranked_bar`) | Compares two sizes | |
| **Market** | | | Top-3 share of points · Top-3 share of wins · Median top-3 run · Longest top-3 run |
| 4a Top-3 share of points and of wins by season | Two lines side by side (`charts.trend_line`) | Change over time, one line per chart | |
| 4b Chasing pack for one season | Ranked bar of points (`charts.ranked_bar`), then a table with the gap to 3rd | Bars show who is closest to the top 3; the table holds the exact gaps | |
| 4c Top-3 runs by team | Table (`st.dataframe`) | Exact values to look up | |
| 4d Median and longest top-3 run | The two run tiles | Two numbers, answered directly | |

Numbers in the drawings are examples (2025 values from the spec's acceptance
criteria where one exists); the app computes every one from the data.

### Saturday: the qualifying package's case

```
┌ Sidebar ─────────────┐ ┌──────────────────────────────────────────────────────────────┐
│ Seasons              │ │ Saturday                                                     │
│ [1958 ━━●━━━━━━●━ 2025]│ │ Takeaway: Pole won 66.7% of races in 2025; a car starting    │
│  default 2000–2025   │ │ 11th or lower almost never reaches the podium.               │
│                      │ │                                                              │
│                      │ │ ┌ Races won ───┐ ┌ Points rate, ──┐ ┌ Podium rate, ──┐       │
│                      │ │ │ from pole    │ │ 11th or lower  │ │ 11th or lower  │       │
│                      │ │ │ 66.7%        │ │ 22.4%          │ │ 0.9%           │       │
│                      │ │ │ +x.x vs avg  │ │ +x.x vs avg    │ │ -x.x vs avg    │       │
│                      │ │ └──────────────┘ └────────────────┘ └────────────────┘       │
│                      │ │                                                              │
│                      │ │ 1a  Pole won 66.7% of races in 2025          [line, by season]│
│                      │ │     caption: share of races won from grid slot 1, seasons    │
│                      │ │                                                              │
│                      │ │ 1b  Grid slot 1 wins 66.7%; slot 20 never wins               │
│                      │ │     [probability grid: start slot 1–20 down, finish across] │
│                      │ │     [table: slot · starters · avg finish · win % · podium %] │
│                      │ │                                                              │
│                      │ │ 1c  22.4% of cars starting 11th or lower scored points       │
│                      │ │     [line, by season]  (podium rate is the third tile)       │
└──────────────────────┘ └──────────────────────────────────────────────────────────────┘
```

### Race day: the race-day package's case

```
┌ Sidebar ─────────────┐ ┌──────────────────────────────────────────────────────────────┐
│ Seasons              │ │ Race day                                                     │
│ [1994 ━━●━━━━━━●━ 2025]│ │ Takeaway: Mechanical retirements fell from 24.6% (2000) to   │
│  default 2000–2025   │ │ 3.2% (2025); faster pit stops gain only a fraction of a place.│
│                      │ │                                                              │
│                      │ │ ┌ Mechanical ──┐ ┌ Top-10 starters┐ ┌ Places gained, ─┐      │
│                      │ │ │ retirements  │ │ mechanical rate│ │ faster stoppers │      │
│                      │ │ │ 3.2%         │ │ 2.1%           │ │ 0.67            │      │
│                      │ │ │ -21.4 vs 2000│ │ -x.x vs avg    │ │ +0.13 vs slower │      │
│                      │ │ └──────────────┘ └────────────────┘ └─────────────────┘      │
│                      │ │                                                              │
│                      │ │ ── Reliability ──                                            │
│                      │ │ 2a  Mechanical retirements fell to 3.2%  │ 2b  Top-10 starters│
│                      │ │     [line, by season]                    │     at 2.1%       │
│                      │ │                                          │     [line]        │
│                      │ │ ── Pit crew ──                                               │
│                      │ │ 3a  McLaren had a 23.113 s median stop and won the title     │
│                      │ │     [scatter: median stop (s) across, championship           │
│                      │ │      position down, one dot per team-season]                 │
│                      │ │                                                              │
│                      │ │ 3b  Faster stoppers gained 0.67 places, slower 0.54          │
│                      │ │     [ranked bar: two bars]                                   │
└──────────────────────┘ └──────────────────────────────────────────────────────────────┘
```

### Market: who to sell to

```
┌ Sidebar ─────────────┐ ┌──────────────────────────────────────────────────────────────┐
│ Seasons              │ │ Market                                                       │
│ [1958 ━━●━━━━━━●━ 2025]│ │ Takeaway: The top 3 took 66.4% of points and every win in    │
│  default 2000–2025   │ │ 2025; Ferrari leads a chasing pack of 7.                     │
│                      │ │                                                              │
│ Chasing-pack season  │ │ ┌ Top-3 share ┐ ┌ Top-3 share ┐ ┌ Median top-3 ┐ ┌ Longest ┐│
│ [ 2025 ▾ ]           │ │ │ of points   │ │ of wins     │ │ run          │ │ run     ││
│  drives 4b only      │ │ │ 66.4%       │ │ 100.0%      │ │ 4 seasons    │ │ 15      ││
│                      │ │ └─────────────┘ └─────────────┘ └──────────────┘ └─────────┘│
│                      │ │                                                              │
│                      │ │ 4a  The top 3 took 66.4% of points in 2025                   │
│                      │ │     [line: points share]  │  [line: wins share]              │
│                      │ │                                                              │
│                      │ │ 4b  Ferrari led the chasing pack, 53 points behind 3rd       │
│                      │ │     [ranked bar: points, 4th place and below]                │
│                      │ │     [table: team · position · points · gap to 3rd]           │
│                      │ │                                                              │
│                      │ │ 4c  Ferrari's 15-season run is the longest; Red Bull's is    │
│                      │ │     still going                                              │
│                      │ │     [table: team · first season · last season · length]      │
│                      │ │ 4d  answered by the median and longest run tiles             │
└──────────────────────┘ └──────────────────────────────────────────────────────────────┘
```

---

## Make it yours

<What your team made its own, and why, in a few sentences, in your own words. Written at the end of /dashkit:make-it-yours.>

---

## Style rules

These are the house style. Until Make it yours, change a rule only for a
reason the stakeholder gives; in Make it yours the look is the team's to
change, with this file updated in the same commit.

### Page

- Each screen opens with one sentence stating the main takeaway, then a row
  of three or four headline numbers (`charts.kpi_row`), each shown against a
  comparison: last year, a target, or the average.
- Then one section per framed question, in the order the stakeholder's
  decision needs them.
- Filters sit in the sidebar and apply to the whole screen. Their defaults
  show the most recent complete period.
- The cover page, where the app opens, is the exception to the rules above:
  it shows the database's name and the stakeholder brief, word for word, and
  needs no takeaway, headline numbers, or filters. How it looks is the
  team's, from Make it yours.

### Choosing a chart

| The question compares | Chart | Helper |
|---|---|---|
| Items ranked by size | Horizontal bars, largest at the top | `charts.ranked_bar` |
| Change over time | A line | `charts.trend_line` |
| Shares of a whole (up to five parts) | Horizontal bars of percentages, not a pie | `charts.ranked_bar(kind="percent")` |
| Exact values someone will look up | A table | `st.dataframe` |
| Two measures against each other | A scatter, one dot per item, the highlighted item in the accent color | `charts.scatter` |
| Where each starting slot finishes (a distribution) | A probability grid: start slot down, finish slot across, darker accent = more likely | `charts.heat_grid` |

Anything else (a distribution, two measures against each other): agree on
the chart with the team before building it, and add a row here.

### Words

- Every section's headline states its takeaway with the number, computed
  from the data: "The South earns 35% of sales", not "Sales by region"
  (`charts.headline`).
- Under the headline, one caption: the metric, its period, and its filters,
  as `spec.md` defines them.
- Labels in plain words, never column names: "Revenue", not
  `total_revenue`. Sentence case.

### Numbers

- Money in whole dollars ($1,234), with cents under $10 ($5.65); counts
  with separators (1,234); percentages to one decimal (12.3%).
- Bars start at zero.

### Color

- One accent color for what the headline is about; neutral gray for
  everything else; red only for a loss or a miss.
- A category keeps the same color on every chart.
- On a tile's comparison, green marks a change for the better and red a
  change for the worse. Where a lower number is better, such as mechanical
  retirements, a fall is green. Where neither direction is better, such as
  the top-3 share, the comparison is gray.
- Color never carries a meaning alone: the headline or a label says it too.
- Nothing decorative: no 3-D, no background images, gridlines only where
  reading a value needs them.

### When there is nothing to show

- A filter that leaves no rows shows a short note (`charts.nothing_to_show`)
  in place of an error or an empty chart.
