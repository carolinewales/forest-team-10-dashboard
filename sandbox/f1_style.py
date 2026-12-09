"""The sandbox's race-broadcast look, shared by every screen.

Palette, page CSS and motion, the animated background, and small building
blocks (header with start lights, timing-tower tiles, sector headings, chart
skin). Sandbox only.
"""

import streamlit as st

from dashboard import charts

RED, AMBER, GREEN = "#E10600", "#FFB800", "#2BD96B"
INK, MUTED, GRID, CARD = "#F2F3F5", "#8A919C", "#262A32", "#16181E"
NEUTRAL = "#4A515C"
FONT = "Titillium Web, Segoe UI, sans-serif"
charts.ACCENT, charts.NEUTRAL = RED, NEUTRAL  # the house helpers read these at call time

ERAS = {1983: "flat-bottom", 1994: "refuelling returns", 2010: "refuelling banned",
        2011: "DRS", 2014: "hybrid era", 2017: "wider cars", 2022: "ground effect"}

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Titillium+Web:ital,wght@0,400;0,600;0,700;0,900;1,900&display=swap');
html, body, [class*="css"], .stMarkdown, p, label, .stCaption { font-family: FONT; }
.block-container { padding-top: 1.2rem; max-width: 1280px; }
h1, h2, h3, h4 { font-family: FONT !important; letter-spacing: -0.01em; }
[data-testid="stSidebar"] { border-right: 1px solid GRID; }
[data-testid="stSidebar"] > div { background: #16181Ef2 !important; }
[data-testid="stSidebarNav"] a span { font-weight: 700; letter-spacing: .08em; text-transform: uppercase; font-size: .85rem; }
[data-testid="stSidebarNav"] a[aria-current="page"] { background: RED22; border-left: 3px solid RED; }
/* sliders: thicker track, white handle ringed in the accent (glow only on hover or focus), value in a quiet dark chip */
[data-testid="stSlider"] label p { font-weight: 600; }
[data-testid="stSlider"] [role="group"] { margin-top: 12px; }
[data-testid="stSlider"] [role="group"] > div > div:first-child { height: 6px; border-radius: 3px; }
[data-testid="stSlider"] div:has(> [data-testid="stSliderThumbValue"]) { width: 18px; height: 18px;
  background: INK; border: 3px solid RED; box-shadow: 0 2px 6px #0008;
  transition: scale .12s, box-shadow .12s; }
[data-testid="stSlider"] div:has(> [data-testid="stSliderThumbValue"]):hover,
[data-testid="stSlider"] div:has(> [data-testid="stSliderThumbValue"]):focus-within {
  scale: 1.15; box-shadow: 0 0 0 6px RED44, 0 2px 8px #000a; }
[data-testid="stSliderThumbValue"] { background: CARD; border: 1px solid #3A3F49; border-radius: 3px; padding: 0 7px;
  white-space: nowrap; translate: 0 -6px; }
[data-testid="stSliderThumbValue"] p { color: INK; font-family: FONT; font-weight: 700;
  font-size: .8rem; line-height: 20px; margin: 0; }
[data-testid="stSliderTickBar"] p { color: MUTED; font-size: .72rem; font-weight: 600; letter-spacing: .06em; }
.checker { height: 10px; margin: 0 0 18px; opacity: .85;
  background: repeating-conic-gradient(INK 0 25%, #0E0F13 0 50%) 0 0 / 10px 10px; }
.hero { display: flex; align-items: center; justify-content: space-between; gap: 24px; }
.eyebrow { color: RED; font-weight: 700; letter-spacing: .22em; font-size: .8rem; text-transform: uppercase; }
.title { font-weight: 900; font-style: italic; font-size: 3.6rem; line-height: 1; margin: 4px 0 6px;
  text-transform: uppercase; letter-spacing: -0.02em; }
.title span { color: RED; }
.lights { position: relative; display: flex; gap: 10px; padding: 12px 16px; background: #000; border-radius: 10px;
  border: 1px solid GRID; }
.lights i { width: 26px; height: 26px; border-radius: 50%; }
.lede { font-size: 1.35rem; font-weight: 600; color: INK; margin: 14px 0 22px; max-width: 980px; }
/* red reads thinner on dark, so it needs extra weight to match; div.lede beats Streamlit's own `b` rule */
div.lede b { color: RED; font-weight: 800; }
.tower { display: grid; gap: 12px; margin-bottom: 8px; }
.tile { background: CARD; border: 1px solid GRID; border-left: 5px solid RED;
  border-radius: 4px 10px 10px 4px; padding: 14px 18px 12px; }
.tile .lab { color: MUTED; font-size: .78rem; letter-spacing: .14em; text-transform: uppercase; font-weight: 600; }
.tile .val { font-size: 2.6rem; font-weight: 900; font-style: italic; line-height: 1.05; color: INK; }
.tile .val small { font-size: 1.1rem; color: MUTED; font-style: normal; font-weight: 700; margin-left: 4px; }
.tile .del { font-size: .85rem; font-weight: 700; }
/* Section divider styled as a timing-screen sector split: faint hairline, short glowing red marker */
.kerb { position: relative; height: 1px; margin: 48px 0 20px;
  background: linear-gradient(90deg, #ffffff2e, #ffffff0d 70%, transparent); }
.kerb::before { content: ""; position: absolute; left: 0; top: -1px; width: 72px; height: 3px; border-radius: 2px;
  background: RED; box-shadow: 0 0 12px RED99; transform-origin: left; }
.sector { display: inline-block; background: RED; color: #fff; font-weight: 900; font-style: italic;
  padding: 2px 12px; border-radius: 3px; letter-spacing: .12em; font-size: .78rem; margin-bottom: 6px;
  text-transform: uppercase; }
.sector.ghost { background: transparent; border: 1px solid RED; color: RED; }
.sec-title { font-size: 1.8rem; font-weight: 800; margin: 2px 0 2px; color: INK; }
.sec-note { color: #C9CED6; font-size: .95rem; margin-bottom: 6px; }
.legend-dot { display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin: 0 5px 0 12px; }

/* Leaderboard (timing tower) rows */
.board { background: CARD; border: 1px solid GRID; border-radius: 10px; overflow: hidden; }
.row { display: grid; grid-template-columns: 54px 1fr 90px 1.2fr 92px; align-items: center; gap: 10px;
  padding: 9px 16px; border-bottom: 1px solid GRID; animation: tower .5s cubic-bezier(.2,.9,.2,1) both;
  animation-delay: var(--d, 0s); }
.row:last-child { border-bottom: 0; }
.row:hover { background: #ffffff08; }
.row .pos { font-weight: 900; font-style: italic; font-size: 1.15rem; }
.row .team { font-weight: 700; letter-spacing: .04em; text-transform: uppercase; }
.row .pts { text-align: right; font-weight: 700; font-variant-numeric: tabular-nums; }
.row .gap { text-align: right; font-weight: 700; color: AMBER; font-variant-numeric: tabular-nums; }
.row .bar { height: 8px; background: #ffffff0d; border-radius: 4px; overflow: hidden; }
.row .bar i { display: block; height: 100%; background: NEUTRAL; border-radius: 4px; transform-origin: left;
  animation: grow .9s cubic-bezier(.2,.9,.2,1) both; animation-delay: calc(var(--d, 0s) + .15s); }
.row.lead .bar i { background: RED; }
.row.top { opacity: .55; }
.row.top .gap { color: MUTED; }
.cut { padding: 4px 16px; font-size: .72rem; letter-spacing: .2em; font-weight: 700; color: RED;
  background: RED14; border-bottom: 1px solid GRID; }
@keyframes grow { from { transform: scaleX(0); } to { transform: scaleX(1); } }

/* Head-to-head duel bars */
.duel { display: grid; gap: 14px; }
.duel .lane { display: grid; grid-template-columns: 150px 1fr 120px; align-items: center; gap: 14px; }
.duel .who { font-weight: 900; font-style: italic; text-transform: uppercase; letter-spacing: .06em; }
.duel .track { height: 30px; background: #ffffff0a; border-radius: 4px; overflow: hidden; position: relative; }
.duel .track i { position: absolute; inset: 0 auto 0 0; border-radius: 4px; transform-origin: left;
  animation: grow 1.4s cubic-bezier(.2,.9,.2,1) both; }
.duel .num { font-size: 1.6rem; font-weight: 900; font-style: italic; text-align: right; }
.duel .num small { font-size: .8rem; color: MUTED; font-style: normal; display: block; font-weight: 600; }

/* Cover: head-to-head package cards */
.h2h { display: grid; grid-template-columns: 1fr 64px 1fr; gap: 0; align-items: stretch; margin-top: 6px; }
.pkg { background: CARD; border: 1px solid GRID; border-radius: 12px; padding: 18px 20px 10px;
  position: relative; overflow: hidden; animation: fromleft .7s cubic-bezier(.2,.9,.2,1) both .3s; }
.pkg.right { animation-name: fromright; }
.pkg::before { content: ""; position: absolute; inset: 0 0 auto 0; height: 4px;
  background: linear-gradient(90deg, RED, RED66 55%, transparent); }
.pkg .day { color: RED; font-weight: 700; letter-spacing: .2em; font-size: .75rem; text-transform: uppercase; }
.pkg .name { font-weight: 900; font-style: italic; font-size: 1.9rem; text-transform: uppercase; line-height: 1.05;
  margin: 2px 0 4px; }
.pkg .camp { color: MUTED; font-size: .92rem; margin-bottom: 10px; }
.ev { display: grid; grid-template-columns: 112px 1fr; gap: 12px; align-items: center; padding: 14px 0;
  border-top: 1px solid GRID; cursor: default; }
.ev .big { font-size: 1.9rem; font-weight: 900; font-style: italic; line-height: 1; }
.ev .big small { font-size: .8rem; font-weight: 700; font-style: normal; color: MUTED; margin-left: 3px; }
.ev .lab2 { font-size: 1rem; font-weight: 700; color: INK; }
.ev .det { font-size: .82rem; color: MUTED; line-height: 1.35; margin-top: 3px; }
.vs { display: flex; align-items: center; justify-content: center; }
.vs b { width: 52px; height: 52px; border-radius: 50%; background: RED; color: #fff; display: flex;
  align-items: center; justify-content: center; font-weight: 900; font-style: italic; font-size: 1.1rem;
  box-shadow: 0 0 24px RED88; animation: pulse 2.4s ease-in-out 2 1s; }
@keyframes pulse { 50% { transform: scale(1.08); box-shadow: 0 0 34px RED; } }
@keyframes fromleft { from { opacity: 0; transform: translateX(-60px); } to { opacity: 1; transform: none; } }
@keyframes fromright { from { opacity: 0; transform: translateX(60px); } to { opacity: 1; transform: none; } }
.buyers { background: CARD; border: 1px solid GRID; border-left: 5px solid RED; border-radius: 4px 12px 12px 4px;
  padding: 16px 20px; display: grid; grid-template-columns: 1.2fr 1fr; gap: 20px; align-items: center; }
.chips { display: flex; flex-wrap: wrap; gap: 8px; }
.chip { border: 1px solid GRID; border-radius: 999px; padding: 4px 12px; font-weight: 700; font-size: .85rem;
  letter-spacing: .05em; text-transform: uppercase; }
.chip.top { color: MUTED; }
.chip.pack { border-color: RED; color: INK; background: RED1a; }
/* Cover evidence links: on the cards' grid, each flush with its card's left edge */
.st-key-evidence_links { display: grid !important; grid-template-columns: 1fr 64px 1fr; gap: 0 !important; }
.st-key-evidence_links > div:nth-child(2) { grid-column: 3; }
.st-key-evidence_links a { padding-left: 0 !important; }
/* Cover source row: the brief link's text ends exactly at the cards' right edge */
.st-key-source_row a { padding-right: 0 !important; }
/* ...and the source line never runs past the left card (cards: 1fr 64px 1fr), wrapping on narrow screens */
.st-key-source_row > [data-testid="stElementContainer"]:first-child { max-width: calc(50% - 32px); }
.tile .hint { cursor: help; opacity: .65; font-size: .8rem; letter-spacing: 0; }
.tie { display: inline-flex; gap: 10px; align-items: center; color: GREEN; font-weight: 700; font-size: .9rem;
  border: 1px solid #2BD96B55; background: #2BD96B12; border-radius: 6px; padding: 6px 12px; margin-top: 12px; }
.tie span { color: MUTED; font-weight: 600; }
.tie.warn { color: AMBER; border-color: #FFB80055; background: #FFB80012; }
.tie.warn span { color: #C9CED6; }
.tie { flex-wrap: wrap; letter-spacing: .04em; }

/* ---- Motion ---- */
html, body, [data-testid="stApp"], [data-testid="stAppViewContainer"], [data-testid="stMain"],
[data-testid="stHeader"] { background: transparent !important; }
html, body { background: #0E0F13 !important; }
.bgfx { position: fixed; inset: 0; z-index: -1; pointer-events: none; overflow: hidden;
  background: repeating-linear-gradient(45deg, #ffffff05 0 2px, transparent 2px 6px),
              radial-gradient(ellipse at 70% -10%, RED22, transparent 60%), #0E0F13; }
.bgfx video { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; opacity: .28;
  filter: grayscale(.4) contrast(1.1); }
.bgfx .shade { position: absolute; inset: 0;
  background: linear-gradient(180deg, #0E0F13cc 0%, #0E0F13ee 55%, #0E0F13 100%); }
/* Cover flyby: brighter than the ambient video so it reads as footage, still dimmed behind the cards */
.bgfx.flyby video { opacity: .5; filter: grayscale(.2) contrast(1.05); }
.bgfx.flyby .shade { background: linear-gradient(180deg, #0E0F1388 0%, #0E0F13cc 60%, #0E0F13 100%); }
/* Market slideshow: photos crossfade behind the page (timing set in slideshow()) */
.bgfx.slides .shade { background: linear-gradient(180deg, #0E0F1355 0%, #0E0F13aa 50%, #0E0F13dd 100%); }
.bgfx .slide { position: absolute; inset: 0; opacity: 0; display: flex; align-items: flex-end; gap: 2vw;
  padding: 6vh 3vw 0; box-sizing: border-box; }
.bgfx .slide img { height: 100%; width: auto; min-width: 0; object-fit: contain; filter: grayscale(.2) contrast(1.05); }
/* each photo fades out at its inner and top edges, so no straight line shows where it ends */
.bgfx .slide.right { justify-content: flex-end; }
.bgfx .slide.right img { -webkit-mask-image: linear-gradient(to right, transparent, #000 35%), linear-gradient(to bottom, transparent, #000 18%);
  mask-image: linear-gradient(to right, transparent, #000 35%), linear-gradient(to bottom, transparent, #000 18%);
  -webkit-mask-composite: source-in; mask-composite: intersect; }
.bgfx .slide.right img + img { -webkit-mask-image: linear-gradient(to bottom, transparent, #000 18%);
  mask-image: linear-gradient(to bottom, transparent, #000 18%); }  /* the second of a pair keeps its inner edge */
/* shortcut: clears the default 300px sidebar; a collapsed sidebar just leaves a wider margin */
.bgfx .slide.left { justify-content: flex-start; padding-left: calc(300px + 3vw); }
.bgfx .slide.left img { -webkit-mask-image: linear-gradient(to left, transparent, #000 35%), linear-gradient(to bottom, transparent, #000 18%);
  mask-image: linear-gradient(to left, transparent, #000 35%), linear-gradient(to bottom, transparent, #000 18%);
  -webkit-mask-composite: source-in; mask-composite: intersect; }
/* the chasing pack: cars in a row, nose to tail, each photo softened to an oval so the row reads as one */
.bgfx .slide.row { align-items: center; justify-content: center; gap: 0; padding: 0 2vw 0 calc(300px + 2vw); }
.bgfx .slide.row img { height: auto; width: calc(100% / 3);
  -webkit-mask-image: radial-gradient(ellipse at center, #000 45%, transparent 72%); mask-image: radial-gradient(ellipse at center, #000 45%, transparent 72%); }
.bgfx .slide.full { padding: 0; }
.bgfx .slide.full img { width: 100%; object-fit: cover; }
.photo-credits { font-size: .68rem; color: MUTED; margin-top: 8px; }
.photo-credits a { color: MUTED; }
/* Cover verdict: one line summing the evidence tags */
.verdict { margin: 18px 0 6px; padding: 14px 18px; background: CARD; border: 1px solid GRID;
  border-left: 5px solid RED; border-radius: 4px 10px 10px 4px; font-size: 1.1rem; font-weight: 600; color: INK; }
.verdict span { display: block; color: RED; font-size: .72rem; font-weight: 700; letter-spacing: .2em;
  text-transform: uppercase; margin-bottom: 4px; }
.verdict b { color: RED; font-weight: 800; }
.verdict .vgrid { display: grid; grid-template-columns: 1fr 64px 1fr; margin-top: 8px; }
.verdict .vgrid3 { display: grid; grid-template-columns: repeat(3, 1fr); gap: 24px; margin-top: 8px; }
.verdict .vname { color: INK; font-weight: 800; font-style: italic; text-transform: uppercase; font-size: .95rem; }
.verdict .vscore b { font-size: 2.2rem; font-weight: 900; font-style: italic; line-height: 1.1; }
.verdict .vscore small { color: MUTED; font-size: .95rem; font-weight: 700; margin-left: 6px; }
.verdict .vsub { color: MUTED; font-size: .85rem; }
.verdict .vside .chips { margin-top: 10px; }
.verdict .vfoot { margin-top: 14px; padding-top: 12px; border-top: 1px solid GRID; }
.verdict .mini .lab { color: MUTED; font-size: .7rem; font-weight: 700; letter-spacing: .16em; text-transform: uppercase; }
.verdict .mini .val { font-size: 1.5rem; font-weight: 900; font-style: italic; line-height: 1.2; }
.verdict .mini .val small { color: MUTED; font-size: .85rem; font-weight: 700; font-style: normal; margin-left: 4px; }
.verdict .mini .sub { color: MUTED; font-size: .8rem; font-weight: 500; }
.verdict .vcall { color: MUTED; font-size: .85rem; margin-top: 12px; padding-top: 10px; border-top: 1px solid GRID; }
/* Photo banner at the top of each screen */
.banner { position: relative; height: 200px; margin: 0 0 14px; border-radius: 12px; overflow: hidden;
  border: 1px solid GRID; }
.banner img { width: 100%; height: 100%; object-fit: cover; object-position: center var(--y, 50%);
  filter: saturate(.85) contrast(1.05); display: block; }
.banner::after { content: ""; position: absolute; inset: 0; pointer-events: none;
  background: linear-gradient(90deg, #0E0F13d9 0%, #0E0F1340 45%, transparent 75%),
              linear-gradient(0deg, #0E0F13 0%, transparent 45%); }
.banner .credit { position: absolute; right: 10px; bottom: 6px; z-index: 1; font-size: .68rem; color: MUTED; }
.banner .credit a { color: MUTED; }
.bgfx .streak { position: absolute; left: 0; height: 2px; width: 32vw; border-radius: 2px; opacity: 0;
  background: linear-gradient(90deg, transparent, RED, #fff8, transparent); animation: streak linear 2 both; }
@keyframes streak { 0% { transform: translateX(-40vw); opacity: 0; } 10% { opacity: .35; }
  90% { opacity: .35; } 100% { transform: translateX(140vw); opacity: 0; } }
.lights i { background: #2A0503; box-shadow: inset 0 -3px 6px #0008;
  animation: lighton .12s var(--d) forwards, lightout .1s 3.1s forwards; }
@keyframes lighton { to { background: RED; box-shadow: 0 0 18px RED, 0 0 4px #fff6 inset; } }
@keyframes lightout { to { background: #2A0503; box-shadow: inset 0 -3px 6px #0008; } }
.lights-wrap { text-align: center; }
.lights-wrap .go { color: INK; font-weight: 900; font-style: italic; letter-spacing: .3em; font-size: .8rem;
  margin-top: 8px; opacity: 0; animation: go .5s 3.15s forwards; }
@keyframes go { from { opacity: 0; transform: scale(1.6); letter-spacing: .8em; } to { opacity: 1; transform: none; } }
.title { animation: launch .9s cubic-bezier(.2,.9,.2,1) both; }
@keyframes launch { from { opacity: 0; transform: translateX(-80px) skewX(-18deg); filter: blur(8px); }
  to { opacity: 1; transform: none; filter: none; } }
.eyebrow, .lede { animation: fadeup .7s .25s both; }
@keyframes fadeup { from { opacity: 0; transform: translateY(12px); } to { opacity: 1; transform: none; } }
.tile { position: relative; overflow: hidden; animation: tower .55s cubic-bezier(.2,.9,.2,1) both;
  animation-delay: var(--d, 0s); }
@keyframes tower { from { opacity: 0; transform: translateX(-30px); } to { opacity: 1; transform: none; } }
.tile::after { content: ""; position: absolute; inset: 0; transform: translateX(-100%);
  background: linear-gradient(100deg, transparent 30%, #ffffff14 50%, transparent 70%);
  animation: sheen 1.1s calc(var(--d, 0s) + .5s) ease-out forwards; }
@keyframes sheen { to { transform: translateX(100%); } }
.tile:hover { border-left-color: #fff; transform: translateY(-2px); transition: transform .15s; }
@keyframes sweep { from { transform: scaleX(0); } to { transform: scaleX(1); } }
@supports (animation-timeline: view()) {
  .sector, .sec-title { animation: fadeup linear both; animation-timeline: view(); animation-range: entry 0% entry 60%; }
  .kerb::before { animation: sweep linear both; animation-timeline: view(); animation-range: entry 0% entry 40%; }
}
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; transition: none !important; }
  .lights i { background: RED; }
  .lights-wrap .go, .tile, .title, .row { opacity: 1; }
  .bgfx video, .bgfx .streak { display: none; }
  .bgfx .slide:first-of-type { opacity: .55; }  /* no slideshow: the first photo stays */
}
</style>
"""

# Background streaks play two passes on load, then stop, so motion never competes with the data.
STREAKS = [(12, 2.6, .0), (34, 2.2, .6), (58, 2.8, 1.1), (76, 2.0, .3), (90, 2.4, .9)]
# Cover flyby: 2021 Russian GP, cars leaving the grid. rubin16, CC BY-SA 4.0, via Wikimedia Commons.
FLYBY = "https://upload.wikimedia.org/wikipedia/commons/1/1e/2021_Russian_Grand_Prix_-_start_for_warm-up.webm"
FLYBY_PAGE = "https://commons.wikimedia.org/wiki/File:2021_Russian_Grand_Prix_-_start_for_warm-up.webm"


# Market background slideshow. Copies live in static/market (Streamlit's static folder) so a full room
# never waits on Wikimedia; each is credited on the page as its licence asks. (file, short name, credit, source)
COMMONS = "https://commons.wikimedia.org/wiki/File:"
SLIDES = [
    # Not openly licensed (these two): the team chose them for this class project; credited with their source.
    ("hamilton-trophy-turkey-2020.jpg", "Hamilton with the trophy, Turkey 2020",
     "via Reddit, photographer unknown; used for a class project", "https://i.redd.it/q63jb5ba6hz51.jpg"),
    ("verstappen-trophy-abu-dhabi-2021.jpg", "Verstappen with the trophy, Abu Dhabi 2021",
     "via Pinterest, photographer unknown; used for a class project",
     "https://i.pinimg.com/originals/f1/07/c9/f107c975eaccf8bc74007b6194b5851b.jpg"),
    # Openly licensed, from Wikimedia Commons: three chasing-pack cars (one series, same corner) and the buyers.
    ("pack-alpine-austria-2023.jpg", "Alpine, Austria 2023", "Lukas Raich, CC BY-SA 4.0",
     COMMONS + "FIA_F1_Austria_2023_Nr._10_(1).jpg"),
    ("pack-williams-austria-2023.jpg", "Williams, Austria 2023", "Lukas Raich, CC BY-SA 4.0",
     COMMONS + "FIA_F1_Austria_2023_Nr._23_(1).jpg"),
    ("pack-haas-austria-2023.jpg", "Haas, Austria 2023", "Lukas Raich, CC BY-SA 4.0",
     COMMONS + "FIA_F1_Austria_2023_Nr._20_(1).jpg"),
    ("pit-wall-engineers-singapore-2010.jpg", "Engineers on the pit wall, Singapore 2010", "LG Electronics, CC BY 2.0",
     COMMONS + "Red_Bull_team_on_the_pit_lane_wall_-_2010_Singapore_Grand_Prix.jpeg"),
]
# The show, in order: one slide per entry, (where it sits, the photos on it). Each photo is credited from SLIDES.
SHOW = [
    ("right", ["hamilton-trophy-turkey-2020.jpg"]),
    ("left", ["verstappen-trophy-abu-dhabi-2021.jpg"]),
    ("row", ["pack-alpine-austria-2023.jpg", "pack-williams-austria-2023.jpg", "pack-haas-austria-2023.jpg"]),  # the chasing pack, in 2023 order
    ("full", ["pit-wall-engineers-singapore-2010.jpg"]),
]
SLIDE_SECONDS = 8


def slideshow() -> str:
    """The SHOW as background slides, one every SLIDE_SECONDS, each eased into the next with no dark gap, looping."""
    n, slot = len(SHOW), 100 / len(SHOW)
    fade = slot * 0.35  # long, overlapping crossfades: the next slide is half in before this one is half out
    keyframes = (f"@keyframes slide {{ 0% {{opacity:0}} {fade:.2f}% {{opacity:.55}} {slot:.2f}% {{opacity:.55}} "
                 f"{slot + fade:.2f}% {{opacity:0}} 100% {{opacity:0}} }}"
                 f".bgfx .slide {{ animation: slide {n * SLIDE_SECONDS}s ease-in-out infinite both; }}")
    slides = "".join(f'<div class="slide {where}" style="animation-delay:{k * SLIDE_SECONDS}s">'
                     + "".join(f'<img src="app/static/market/{f}" alt="">' for f in files) + "</div>"
                     for k, (where, files) in enumerate(SHOW))
    return f"<style>{keyframes}</style>{slides}"


def slide_credits() -> None:
    """One small line crediting every background photo, linked to its Commons page."""
    links = " · ".join(f'<a href="{page}" target="_blank">{name}</a> ({credit})' for _, name, credit, page in SLIDES)
    st.markdown(f'<div class="photo-credits">Background photos: {links}</div>',
                unsafe_allow_html=True)


def setup(flyby: bool = False, slides: bool = False) -> None:
    """Page CSS plus the background layer; flyby=True plays the Commons flyby clip once, for the cover;
    slides=True runs the photo slideshow, for the Market page."""
    css = CSS
    for name, value in [("FONT", FONT), ("GREEN", GREEN), ("RED", RED), ("AMBER", AMBER), ("INK", INK), ("MUTED", MUTED),
                        ("GRID", GRID), ("CARD", CARD), ("NEUTRAL", NEUTRAL)]:
        css = css.replace(name, value)
    streaks = "".join(f'<span class="streak" style="top:{t}%;animation-duration:{d}s;animation-delay:{w}s">'
                      "</span>" for t, d, w in STREAKS)
    video = f'<video autoplay muted playsinline preload="auto" src="{FLYBY}"></video>' if flyby else ""
    show = slideshow() if slides else ""
    st.markdown(css, unsafe_allow_html=True)
    st.markdown(f'<div class="bgfx{" flyby" if flyby else ""}{" slides" if slides else ""}">{video}{show}<div class="shade"></div>{streaks}</div>',
                unsafe_allow_html=True)


def banner(src: str, alt: str, credit: str, page: str, y: int = 50) -> None:
    """Full-width photo strip with a credit line; y = vertical focus of the crop, in percent."""
    st.markdown(f'<div class="banner" style="--y:{y}%"><img src="{src}" alt="{alt}">'
                f'<div class="credit">Photo: <a href="{page}" target="_blank">{credit}</a></div></div>',
                unsafe_allow_html=True)


def pct(x) -> str:
    return charts.fmt(x, "percent")


def header(eyebrow: str, left: str, right: str, lede: str) -> None:
    """Checkered strip, eyebrow, two-tone title, start lights, one-line takeaway (lede may use <b>)."""
    lights = "".join(f'<i style="--d:{0.5 + 0.5 * k:.1f}s"></i>' for k in range(5))
    st.markdown(f"""
<div class="checker"></div>
<div class="hero">
  <div><div class="eyebrow">{eyebrow}</div><div class="title">{left}<span>{right}</span></div></div>
  <div class="lights-wrap"><div class="lights">{lights}</div><div class="go">LIGHTS OUT</div></div>
</div>
<div class="lede">{lede}</div>""", unsafe_allow_html=True)


# Plain-English help for each tile, matched on the start of its label (longest first), shown on hover.
TILE_HELP = [
    ("Won from 1st on the grid", "Share of races won by the car that started at the front of the grid."),
    ("Points from 11th or lower", "Share of cars that started 11th or further back and still finished in the top 10, "
                         "which score points."),
    ("Podium from 11th or lower", "Share of cars that started 11th or further back and still finished in the top 3."),
    ("Win from ", "Chance of winning from this starting place, over the chosen seasons."),
    ("Podium from ", "Chance of a top-3 finish from this starting place."),
    ("Points from ", "Chance of a top-10 finish, which scores points, from this starting place."),
    ("Did not finish from ", "Share of cars from this starting place that did not reach the finish "
                              "(a breakdown, a crash and the like)."),
    ("Comebacks", "Races where a car started this far back and still got the chosen result."),
    ("Starts from ", "How many times a car started from this place or further back."),
    ("Comeback rate", "Comebacks divided by starts: how often a car from this far back got the chosen result."),
    ("Mechanical retirements", "Share of cars that stopped because a part failed (engine, gearbox and the like). "
                               "Crashes do not count."),
    ("Top-10 starters, mechanical", "The same breakdown rate, for cars that started in the top 10 only."),
    ("Places gained, faster stoppers", "Average places a driver gained in the race when their pit stops were "
                                       "faster than that race's median, against drivers whose stops were slower."),
    ("Top-3 share of points", "Share of all championship points won by that season's three best teams."),
    ("Top-3 share of wins", "Share of all races won by that season's three best teams."),
    ("Median top-3 run", "How many seasons in a row a team typically stays in the top 3."),
    ("Longest top-3 run", "The longest unbroken streak of seasons a team spent in the top 3."),
    ("Teams in the pack", "Teams that finished 4th or lower: the market Anne's theory points to."),
    ("Pack's share of points", "Share of all points that went to the teams 4th or lower."),
    ("Closest gap to P3", "Points between the best chasing team and the team in 3rd."),
]


def tile_help(label: str) -> str:
    return next((text for start, text in TILE_HELP if label.startswith(start)), "")


def tower(tiles: list[dict]) -> None:
    """Timing-tower tiles. Each: label, value (text), optional delta (fraction or number),
    delta_unit ("pts" for percentage points by default), versus, good ("up" or "down")."""
    html = []
    for k, t in enumerate(tiles):
        delta = ""
        if t.get("delta") is not None:
            d, up = t["delta"], t["delta"] >= 0
            good = up if t.get("good", "up") == "up" else not up
            unit = t.get("delta_unit", "pts")
            amount = f"{abs(d) * 100:.1f} pts" if unit == "pts" else f"{abs(d):.2f}{unit}"
            delta = (f'<div class="del" style="color:{GREEN if good else AMBER}">'
                     f'{"▲" if up else "▼"} {amount} {t.get("versus", "")}</div>')
        tip = t.get("help") or tile_help(t["label"])
        hint = f' <span class="hint" title="{tip}">ⓘ</span>' if tip else ""
        html.append(f'<div class="tile" style="--d:{0.35 + 0.15 * k:.2f}s" title="{tip}">'
                    f'<div class="lab">{t["label"]}{hint}</div>'
                    f'<div class="val">{t["value"]}</div>{delta}</div>')
    st.markdown(f'<div class="tower" style="grid-template-columns:repeat({len(tiles)},1fr)">'
                + "".join(html) + "</div>", unsafe_allow_html=True)


def section(tag: str, title: str, note: str, ghost: bool = False) -> None:
    st.markdown(f'<div class="kerb"></div><span class="sector{" ghost" if ghost else ""}">{tag}</span>'
                f'<div class="sec-title">{title}</div><div class="sec-note">{note}</div>',
                unsafe_allow_html=True)


def seasons(first_allowed: int, key: str) -> tuple[int, int]:
    """The Seasons slider, one range for the whole app: every page opens on the range last chosen on any page.

    A page whose data starts later (pit stops: 1994) shows the range from its first season and leaves the
    shared range as it was, so the other pages keep the earlier years.
    """
    shared = st.session_state.setdefault("seasons", (2000, 2025))
    st.session_state[key] = tuple(min(max(year, first_allowed), 2025) for year in shared)

    def keep():
        st.session_state["seasons"] = st.session_state[key]

    return st.slider("Seasons", first_allowed, 2025, key=key, on_change=keep,
                     help="One range for every page: change it here and the other pages follow.")


def tie(label: str, detail: str, warn: bool = False) -> None:
    """A small tie-out chip: green when the points add up race by race, amber (with the reason) when not."""
    cls = "tie warn" if warn else "tie"
    st.markdown(f'<div class="{cls}">✓ {label} <span>{detail}</span></div>', unsafe_allow_html=True)


def note(html: str) -> None:
    st.markdown(f'<div class="sec-note">{html}</div>', unsafe_allow_html=True)


def legend(items: list[tuple[str, str]], tail: str = "") -> None:
    dots = "".join(f'<span class="legend-dot" style="background:{c}"></span>{n}' for c, n in items)
    note(dots + (f" · {tail}" if tail else ""))


def skin(fig, height: int):
    """Broadcast look for any chart: transparent background, light type, faint grid."""
    fig.update_layout(height=height, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font={"family": FONT, "color": INK, "size": 14}, showlegend=False,
                      margin={"l": 0, "r": 70, "t": 10, "b": 0},
                      hoverlabel={"bgcolor": "#000", "bordercolor": RED, "font": {"family": FONT, "color": INK}})
    fig.update_xaxes(color=MUTED, gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    fig.update_yaxes(color=MUTED, gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    return fig


def mark_eras(fig, first: int, last: int):
    """Dotted line and short label for each rule change inside the range."""
    for i, (year, label) in enumerate((y, l) for y, l in ERAS.items() if first < y <= last):
        fig.add_vline(x=year, line={"color": "#8A919C", "dash": "dash", "width": 1.2})
        # Two rows of tags, both above the plot so they never cover the data.
        fig.add_annotation(x=year, y=1.0, yshift=30 if i % 2 == 0 else 4, yanchor="bottom", yref="paper",
                           text=f"<b>{label.upper()}</b>", showarrow=False, xanchor="left", xshift=3,
                           bgcolor="rgba(22,24,30,.92)",
                           bordercolor="#5A606B", borderwidth=1, borderpad=3,
                           font={"size": 11, "color": "#F2F3F5", "family": FONT})
    fig.update_layout(margin={"t": 64})
    return fig
