# Dashboard spec

## Stakeholder and decision

- **Reader:** Anne Sheridan, Head of Product, Gridline Motorsport (sells data packages to F1 teams).
- **Decision:** at the 2027 product review on December 14, 2026, choose which one data package to build next: a **qualifying package** (one-lap pace) or a **race-day package** (pit stops and reliability). There's budget for only one.
- **Also needed:** which teams to sell it to. Her theory is that the chasing pack, not the dominant few, is the market.
- **Firm rule:** every points figure must match the official championship standings.

## Framed questions

**Q1. Qualifying: how much does where a car starts decide where it finishes?**

1. **1a.** In each season, what share of races were won from pole position?
2. **1b.** For each starting grid position (1st through 20th), what is the average finishing position, and how often does that slot win or reach the podium?
3. **1c.** In each season, what share of cars starting 11th or lower finished in the points, and what share reached the podium?

**Q2. Reliability: are cars finishing more reliably, or does breaking down still decide who scores?**

4. **2a.** In each season, what share of race starters retired with a mechanical failure (engine, gearbox, and similar; not accidents or collisions)?
5. **2b.** In each season, what share of cars starting in the top 10 retired with a mechanical failure?

**Q3. Pit stops: do quicker stops turn into better finishes?**

6. **3a.** In each season (1994 on), how does each team's median pit-stop time compare with its final constructors' championship position?
7. **3b.** In each race, do drivers whose stops were faster than that race's median gain more places from grid to finish than drivers whose stops were slower?

**Q4. Market: do a few teams take nearly all the success, who is the chasing pack, and how long do top teams stay on top?**

"Top" means the top 3 in the official constructors' championship.

8. **4a.** In each season, what share of all points and of all race wins went to the top 3 teams?
9. **4b.** For a chosen season, which teams finished 4th or lower, with their points and their gap to 3rd?
10. **4c.** What are the runs of consecutive seasons each team spent in the top 3 (team, first season, last season, length)?
11. **4d.** What are the median and the longest top-3 run length?

## Metric definitions

**Common rules**

- **Seasons:** default 2000–2025 (the latest complete season); a season filter can change it. 2026 is excluded by default because the data stops after 12 of its 23 races.
- **Starter:** a `race_result` row whose `position_text` is not `DNS`, `DNQ`, `DNP` or `EX`.
- **Classified finisher:** a starter with a `position_number` (not null).
- **Grid slot:** `race_result.grid_position_number`, where the car actually started after penalties. Pit-lane starts (no grid number) are left out of grid-slot metrics.
- **Points:** always the official figures, `race_result.points` per race and `season_constructor_standing.points` per season, never recomputed.
- **Mechanical failure:** a starter whose `reason_retired` is in this list (a car part failed): Engine, Gearbox, Hydraulics, Brakes, Suspension, Electrical, Power unit, Transmission, Driveshaft, Driveshaft hub, Halfshaft, Drivetrain, Differential, Clutch, Oil leak, Oil pressure, Oil line, Fuel pressure, Fuel system, Fuel pump, Fuel leak, Fuel cell, Fuel, Overheating, Cooling system, Coolant leak, Radiator, Water leak, Water pressure, Exhaust, Power loss, Steering, Power steering, Track rod, Throttle, Turbo, Turbocharger, Mechanical, Mechenical, Rear wing, Front wing, Broken wing, Undertray, Broken floor, Chassis, Alternator, Battery, Electronics, Ignition, Spark plugs, Vibrations, Fire, Fire extinguisher, Handling, Pneumatics, Technical defect, Brake bias, Launch control, Traction control, Crankshaft, Hybrid system, Energy storage system failure, KERS failure, Airbox, Wheel bearing, Wheel hub. Crashes, driver illness or injury, rule breaches, withdrawals, and the grey zone (punctures, tyres, wheels, wheel nuts, pit-stop errors, fuel rig, out of fuel) are not mechanical.
- **Counted pit stop:** a `pit_stop` row whose `time_millis` is at most twice that race's median stop time. Longer stops (red flags, repairs, penalties) are left out. Stop time is the whole trip through the pit lane, not the stationary time.
- **Top 3:** positions 1–3 in the official constructors' championship (`season_constructor_standing.position_number`).

| Metric | Formula | Granularity | Filters | Source |
|---|---|---|---|---|
| Pole-win rate (1a) | races won by the car starting from grid slot 1 ÷ races | one row per season | seasons | `race_result.race_id, grid_position_number, position_number`; `race.year` |
| Average finish by grid slot (1b) | mean `position_number` of classified finishers from that slot | one row per grid slot 1–20 | seasons; classified finishers only | `race_result.grid_position_number, position_number`; `race.year` |
| Win rate by grid slot (1b) | starters from that slot with `position_number` = 1 ÷ starters from that slot | one row per grid slot 1–20 | seasons; starters | `race_result.grid_position_number, position_number, position_text`; `race.year` |
| Podium rate by grid slot (1b) | starters from that slot with `position_number` ≤ 3 ÷ starters from that slot | one row per grid slot 1–20 | seasons; starters | `race_result.grid_position_number, position_number, position_text`; `race.year` |
| Back-of-grid points rate (1c) | starters from grid slot ≥ 11 with `points` > 0 ÷ starters from grid slot ≥ 11 | one row per season | seasons; starters; grid slot ≥ 11 | `race_result.grid_position_number, points, position_text`; `race.year` |
| Back-of-grid podium rate (1c) | starters from grid slot ≥ 11 with `position_number` ≤ 3 ÷ starters from grid slot ≥ 11 | one row per season | seasons; starters; grid slot ≥ 11 | `race_result.grid_position_number, position_number, position_text`; `race.year` |
| Mechanical retirement rate (2a) | starters with a mechanical failure ÷ starters | one row per season | seasons; starters | `race_result.reason_retired, position_text`; `race.year` |
| Top-10 starter mechanical rate (2b) | starters from grid slot ≤ 10 with a mechanical failure ÷ starters from grid slot ≤ 10 | one row per season | seasons; starters; grid slot ≤ 10 | `race_result.grid_position_number, reason_retired, position_text`; `race.year` |
| Team median stop time (3a) | median `time_millis` ÷ 1000 of the team's counted stops | one row per team per season | seasons; counted stops | `pit_stop.race_id, constructor_id, time_millis`; `race.year` |
| Final championship position (3a, 4a–4d) | `position_number` as published | one row per team per season | seasons | `season_constructor_standing.year, constructor_id, position_number` |
| Stop speed vs. race (3b) | driver's mean counted stop time in the race compared with that race's median: below = faster, otherwise slower | one row per driver per race | seasons; drivers with ≥ 1 counted stop | `pit_stop.race_id, driver_id, time_millis`; `race.year` |
| Places gained (3b) | `grid_position_number` − `position_number`, averaged for the faster and the slower group | one row per group per season (and overall) | seasons; classified finishers with a grid slot and ≥ 1 counted stop | `race_result.race_id, driver_id, grid_position_number, position_number` |
| Top-3 points share (4a) | sum of `points` for positions 1–3 ÷ sum of `points` for all teams | one row per season | seasons | `season_constructor_standing.year, position_number, points` |
| Top-3 win share (4a) | race wins (`position_number` = 1) by that season's top-3 teams ÷ all race wins | one row per season | seasons | `race_result.constructor_id, position_number`; `race.year`; `season_constructor_standing` |
| Gap to 3rd (4b) | 3rd-placed team's `points` − the team's `points` | one row per team in 4th or lower, for one chosen season | one season (default 2025) | `season_constructor_standing.year, constructor_id, position_number, points` |
| Top-3 run (4c) | each unbroken run of consecutive seasons a team finished in the top 3: first season, last season, length; "ongoing" if the last season is 2025 | one row per run | runs computed over the full history (1958–2025); shown if they overlap the chosen seasons | `season_constructor_standing.year, constructor_id, position_number` |
| Run length summary (4d) | median and maximum of top-3 run lengths | one row for the chosen seasons | runs that overlap the chosen seasons | derived from top-3 runs (4c) |
| Who would buy which package (4b+, added in Make it yours; approved by Brian Mejia-Lopez, Spec Lead) | for each chasing-pack team: average `grid_position_number` (starters with a grid slot), average `position_number` (classified finishers), places gained (as in 3b), mechanical retirement rate (as in 2a), median counted stop (as in 3a). A likely buyer of the **qualifying** package when places gained > 0; of the **race-day** package when the team's mechanical rate is above the whole field's that season. Anne builds one package: a team that fits both would buy **either**; neither is possible. Stop time is shown, not used | one row per team in 4th or lower, for one chosen season | one season (the chasing-pack season) | `race_result`, `race.year`, `pit_stop` (1994 on) |

## Data sources

All tables are in the `public` schema of the `gridline` database; every column below was confirmed by a read-only query on 2026-11-30.

| Table | One row per | Columns used |
|---|---|---|
| `race` | race | `id`, `year` |
| `race_result` | car per race | `race_id`, `driver_id`, `constructor_id`, `position_number`, `position_text`, `grid_position_number`, `points`, `reason_retired` |
| `pit_stop` | pit stop (1994 on) | `race_id`, `driver_id`, `constructor_id`, `time_millis` |
| `season_constructor_standing` | team per season (official constructors' championship, 1958 on) | `year`, `constructor_id`, `position_number`, `points` |

## Screens and interactions

Three screens, organised around Anne's decision: one for each package's case, and one for who to sell to.

| Screen | Answers | Filters |
|---|---|---|
| **Saturday** (the qualifying package's case) | 1a, 1b, 1c | Season range slider, 1958–2025, default 2000–2025 |
| **Race day** (the race-day package's case), in two sections: *Reliability* (2a, 2b) and *Pit crew* (3a, 3b) | 2a, 2b, 3a, 3b | Season range slider, 1994–2025 (pit-stop times start in 1994), default 2000–2025 |
| **Market** (who to sell to) | 4a, 4b, 4c, 4d | Season range slider, 1958–2025, default 2000–2025 (drives 4a, 4c, 4d); chasing-pack season picker, one season, default 2025 (drives 4b) |

Each screen's filters apply only to that screen. Filters pass values to the queries as parameters; there is no free-text input.

## Acceptance criteria

Values were taken from the `gridline` database on 2026-11-30 using the definitions above.

- **AC-1** (question 1a): Given the Saturday screen, when the seasons are set to 2025–2025, then the pole-win rate for 2025 is 66.7% (16 of 24 races).
- **AC-2** (question 1b): Given the Saturday screen, when the seasons are set to 2025–2025, then grid slot 1 shows 24 starters, an average finish of 1.65, a win rate of 66.7% (16 of 24) and a podium rate of 83.3% (20 of 24).
- **AC-3** (question 1b): Given the Saturday screen, when the seasons are set to 2025–2025, then grid slot 20 shows 9 starters, an average finish of 15.00 (classified finishers only), and win and podium rates of 0%.
- **AC-4** (question 1c): Given the Saturday screen, when the seasons are set to 2025–2025, then cars starting 11th or lower show a points rate of 22.4% (48 of 214 starters) and a podium rate of 0.9% (2 of 214).
- **AC-5** (questions 1a–1c): Given the Saturday screen, when it first opens, then the season slider spans 1958–2025 and is set to 2000–2025.
- **AC-6** (question 2a): Given the Race day screen, when the seasons are set to 2000–2025, then the mechanical retirement rate is 24.6% for 2000 (91 of 370 starters) and 3.2% for 2025 (15 of 476 starters).
- **AC-7** (question 2a): Given the mechanical-failure list, when a starter retires with reason Collision, Accident, Spun off, Puncture, Wheel nut or Out of fuel, then that retirement is not counted as mechanical.
- **AC-8** (question 2b): Given the Race day screen, when the seasons are set to 2025–2025, then the top-10 starter mechanical rate is 2.1% (5 of 240 starters).
- **AC-9** (question 3a): Given the Race day screen, when the seasons are set to 2025–2025, then McLaren shows a median stop of 23.113 s over 81 counted stops with championship position 1, and Williams shows 23.834 s with position 5.
- **AC-10** (questions 3a, 3b): Given any race, when a stop takes more than twice that race's median stop time, then it is left out of every pit-stop figure.
- **AC-11** (question 3b): Given the Race day screen, when the seasons are set to 2025–2025, then drivers faster than their race's median gain 0.67 places on average (180 driver-races) and slower drivers gain 0.54 (224 driver-races).
- **AC-12** (questions 2a–3b): Given the Race day screen, when it first opens, then the season slider spans 1994–2025 and is set to 2000–2025.
- **AC-13** (question 4a): Given the Market screen, when the seasons are set to 2025–2025, then the top 3 teams hold 66.4% of points (1,753 of 2,640) and 100% of race wins (24 of 24).
- **AC-14** (question 4a): Given the Market screen, when the seasons are set to 2000–2025, then the lowest top-3 points share is 2012 at 61.3% and the highest is 2002 at 85.5%.
- **AC-15** (question 4b): Given the Market screen, when the chasing-pack season is 2025, then it lists 7 teams from Ferrari (4th, 398 points, 53 behind 3rd) to Alpine (10th, 22 points, 429 behind 3rd).
- **AC-16** (questions 4a, 4b): Given any season, when the Market screen shows a team's season points, then they equal that team's points in the official constructors' standings (2025: McLaren 833, Mercedes 469, Red Bull 451, Ferrari 398).
- **AC-17** (question 4c): Given the Market screen, when the seasons are set to 2000–2025, then Ferrari's run shows 1994–2008 with length 15 (seasons before 2000 counted) and Red Bull's run 2016–2025 is marked ongoing.
- **AC-18** (question 4d): Given the Market screen, when the seasons are set to 2000–2025, then 19 top-3 runs are summarised with a median length of 4 seasons and a longest of 15.
- **AC-19** (questions 4a–4d): Given the Market screen, when it first opens, then the season slider spans 1958–2025 set to 2000–2025, and the chasing-pack season is 2025.
- **AC-20** (question 4a): Given the Market screen, when the chosen seasons include 2007, then it shows the note "2007: McLaren won 8 of 17 races but was excluded from the championship, so its wins are not in the top-3 share." When they do not include 2007, the note is not shown.

## Out of scope

- **Driver-level analysis.** No per-driver rankings or comparisons; Anne sells to teams.
- **The partial 2026 season.** Not in the default view or the tests; the data stops after 12 of 23 races and its standings are not final.
- **Forecasts and revenue.** No predictions of future seasons, package revenue or pricing; the data is historical results only.
- **Sprint races on their own.** Sprint results are not analysed separately; sprint points still count inside the official season totals.
- **Stationary pit-stop time.** The data records only total pit-lane time, so crew speed is measured by pit-lane time.
- **Team budgets and spending.** The database has no financial data, so spending vs. results is not shown.
