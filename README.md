# Gridline Motorsport: 2027 product review dashboard

**Live app:** https://forest-team-10-gridline-motorsports.streamlit.app/

A Streamlit dashboard for Anne Sheridan, Head of Product at Gridline Motorsport, a company that
sells data packages to Formula 1 teams. At the 2027 product review on 14 December 2026, Anne
chooses which one package to build next:

- a **qualifying package** (one-lap pace): does where a car starts decide where it finishes?
- a **race-day package** (reliability and pit stops): do breakdowns and faster stops still decide results?

She also needs to know who to sell it to. Her theory is that the chasing pack, not the dominant
top three, is the market. Her one firm rule: every points figure must match the official
championship standings.

The dashboard answers from Formula 1 race results since 1950 in the [`gridline` database](https://datalake.databasevoyager.com/gridline/), seasons 2000–2025
unless a page says otherwise. It lays out the evidence for each side and recommends the package the numbers favour: today, the qualifying package. Anne makes the call.

## What's in the app

| Page | What it shows |
|---|---|
| **Anne's brief** | The opening page: Anne's email that started the project, word for word |
| **The call** | Both packages head to head: three numbers for each side, the evidence so far, our recommendation, and who buys it |
| **Qualifying package** | Pole-win share by season, where each grid slot tends to finish, and how often the back of the grid scores or reaches the podium |
| **Race-day package** | Mechanical retirement rates, for all starters and for the top 10, and what faster pit stops are worth in places gained |
| **Market** | The top 3's share of points and wins, the chasing pack for any season, and how long teams stay in the top 3 |

Each page has a season slider in the sidebar. Every points figure is checked against the official
constructors' standings, and the app says so on screen.

## Team

| Name | Role |
|---|---|
| Caroline Wales | Delivery Lead |
| Brian Mejia-Lopez | Spec Lead, Design Lead |
| Brinda Laddha | Pitch Lead |
| Aiden Kranz | Data Lead |
| Haoran Zhang | Design Lead |

BAN 6020, Forest Team 10.

## Run it on your laptop

```bash
conda create -n dashboard python=3.12 -y
conda activate dashboard
pip install -r requirements.txt
cp .streamlit/secrets.toml.example .streamlit/secrets.toml   # then fill in the password
streamlit run streamlit_app.py
```

The database sits on the course server; a VPN can block it.

## Test it

```bash
pytest
```

The tests check every number on screen against an independent query of the database. The
database tests skip until `.streamlit/secrets.toml` exists. Every pull request to `main` runs
the full suite on GitHub, and every merge to `main` redeploys the live app.

## What is where

| Path | What it is |
|---|---|
| `streamlit_app.py` | Where the app opens: runs the pages in `sandbox/` (the live app) |
| `sandbox/` | The pages: Anne's brief, The call, Qualifying package, Race-day package, Market |
| `team_app.py` | The team's first screens (Saturday, Race day, Market), kept and tested (`streamlit run team_app.py`) |
| `dashboard/db.py` | Every connection setting, and why |
| `dashboard/metrics.py` | One function per figure on screen |
| `dashboard/charts.py` | Headlines, number tiles, and charts in the house style |
| `.streamlit/config.toml` | The app's colors and font |
| `tests/` | The tests; `test_connection.py` proves the app reads the `gridline` database |
| `briefs/stakeholder-email.md` | Anne's brief |
| `spec.md` | What the dashboard answers, how each figure is defined, and the data it uses |
| `design.md` | Each screen as drawn, and the style rules |
| `ROADMAP.md` | Phases and who did what |
| `ROLES.md` | Who owns what |
| `CLAUDE.md` | What Claude Code reads at the start of every session |
| `tools/progress.py` | The progress tracker the course's Claude Code skills show |
