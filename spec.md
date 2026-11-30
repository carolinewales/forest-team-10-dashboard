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

## Out of scope
