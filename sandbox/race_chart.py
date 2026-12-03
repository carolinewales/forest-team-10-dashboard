"""A Plotly line chart with a race car on it, embedded as a small HTML frame.

The car drives along the line when the chart scrolls into view (the line draws
behind it), then jumps to whichever point the cursor is on. st.plotly_chart
can't run custom browser code, so this renders the figure with plotly.js itself.
Sandbox only.
"""

import json

import streamlit as st
import streamlit.components.v1 as components
from plotly.offline import get_plotlyjs_version

from dashboard.db import get_engine
from dashboard.metrics import read_sql

# The car wears the constructors' champion's colours for the season it is passing.
# Team colours only (no logos), as each team raced in its title years: (body, accent).
LIVERY = {
    "Vanwall": ("#0B5D2A", "#F2F3F5"), "Cooper": ("#1F5E3A", "#F2F3F5"), "Ferrari": ("#DC0000", "#FFD100"),
    "BRM": ("#1A4D2E", "#F07A1A"), "Lotus": ("#0A5C36", "#FFD100"), "Brabham": ("#0E5A3A", "#E8B923"),
    "Matra": ("#1F4E9C", "#F2F3F5"), "Tyrrell": ("#1F3F8C", "#F2F3F5"), "McLaren": ("#E4002B", "#F2F3F5"),
    "Williams": ("#F2F3F5", "#0A3D91"), "Benetton": ("#1C5FAE", "#3AA935"), "Renault": ("#0F4DA8", "#FFD100"),
    "Brawn": ("#F2F3F5", "#D4F01E"), "Red Bull": ("#1E2A5A", "#E30613"), "Mercedes": ("#B8BCC2", "#00D2BE"),
}
ERA = {  # a team's look changed between title runs: (team, first year, last year) -> colours
    ("Lotus", 1972, 1978): ("#111111", "#C9A227"), ("McLaren", 1998, 1998): ("#A7A9AC", "#111111"),
    ("McLaren", 2024, 2099): ("#FF8000", "#1E1E1E"), ("Mercedes", 2020, 2021): ("#16171A", "#00D2BE"),
}
HOUSE = ("#E10600", "#F2F3F5")  # seasons with no champion in the data


@st.cache_data(ttl="1d")
def _champions(_engine) -> dict:
    df = read_sql(_engine, """SELECT s.year, c.name FROM season_constructor_standing s
                              JOIN constructor c ON c.id = s.constructor_id WHERE s.position_number = 1""")
    return dict(zip(df.year, df.name))


def livery(year: int, champions: dict) -> list:
    team = champions.get(year)
    for (name, a, b), colours in ERA.items():
        if team == name and a <= year <= b:
            return [*colours, team]
    return [*LIVERY.get(team, HOUSE), team or ""]


CAR_SVG = """
<svg viewBox="0 0 64 24" width="58" height="22" xmlns="http://www.w3.org/2000/svg">
  <rect x="1" y="3" width="5" height="12" rx="1" fill="#111"/>
  <rect x="0" y="2" width="10" height="3" rx="1" style="fill:var(--body)"/>
  <path d="M6 13 L14 9 L30 8 L36 4 L42 4 L44 8 L56 10 L63 13 L63 15 L6 16 Z" style="fill:var(--body)"/>
  <path d="M33 8 L37 5 L41 5 L42 8 Z" fill="#0E0F13"/>
  <rect x="52" y="14" width="12" height="3" rx="1" style="fill:var(--accent)"/>
  <rect x="14" y="12" width="26" height="2" style="fill:var(--accent)" opacity=".85"/>
  <circle cx="13" cy="16" r="6" fill="#0B0B0B"/><circle cx="13" cy="16" r="2.4" fill="#8A919C"/>
  <circle cx="51" cy="16.5" r="5.5" fill="#0B0B0B"/><circle cx="51" cy="16.5" r="2.2" fill="#8A919C"/>
</svg>"""

TEMPLATE = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Titillium+Web:wght@400;600;700;900&display=swap" rel="stylesheet">
<script src="https://cdn.plot.ly/plotly-__PJS__.min.js"></script>
<style>
  html, body { margin: 0; background: transparent; overflow: hidden; font-family: 'Titillium Web', sans-serif; }
  #wrap { position: relative; padding-bottom: 40px; }
  #car { position: absolute; left: 0; top: 0; pointer-events: none; opacity: 0;
         --body: #E10600; --accent: #F2F3F5; --glow: #E10600aa;
         filter: drop-shadow(0 0 6px var(--glow)) drop-shadow(0 2px 2px #000); will-change: transform; }
  #car svg * { transition: fill .3s; }
  #car.glide { transition: transform .35s cubic-bezier(.2,.9,.2,1); }
  #replay { position: absolute; right: 70px; bottom: 4px; background: #E10600; color: #fff; border: 0;
            font: 700 12px 'Titillium Web', sans-serif; letter-spacing: .12em; padding: 6px 12px;
            border-radius: 3px; cursor: pointer; }
  #replay:hover { background: #ff2a1f; }
</style></head><body>
<div id="wrap"><div id="chart"></div><div id="car">__CAR__</div>
<button id="replay">&#9654;&nbsp; REPLAY</button></div>
<script>
const SPEC = __SPEC__, T = __TRACE__, XS = __XS__, YS = __YS__, LIV = __LIV__;
const gd = document.getElementById('chart'), car = document.getElementById('car');
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
let driving = null, at = XS.length - 1;

function paint(i) {  // the season's constructors' champion colours
  const [body, accent, team] = LIV[i];
  car.style.setProperty('--body', body); car.style.setProperty('--accent', accent);
  car.style.setProperty('--glow', body + 'aa'); car.title = team;
}

function px(x, y) {
  const L = gd._fullLayout;
  return [L.xaxis.l2p(x) + L._size.l, L.yaxis.l2p(y) + L._size.t];
}
function angleAt(i) {
  const j = i < XS.length - 1 ? i + 1 : i, k = j === i ? i - 1 : i;
  const [x1, y1] = px(XS[k], YS[k]), [x2, y2] = px(XS[j], YS[j]);
  const a = Math.atan2(y2 - y1, x2 - x1) * 180 / Math.PI;
  return Math.max(-35, Math.min(35, a));  // tilt with the line, but never flip on its nose
}
function place(x, y, deg) {
  const [cx, cy] = px(x, y);
  car.style.transform = `translate(${cx - 29}px, ${cy - 17}px) rotate(${deg}deg)`;
}
function parkBeside(x, y, deg) {
  // Pull up to the point with the nose on it, from the side away from Plotly's hover box,
  // so the car and the box never overlap.
  const [cx, cy] = px(x, y), g = gd.getBoundingClientRect();
  const labels = [...gd.querySelectorAll('.hoverlayer .hovertext')].map(l => l.getBoundingClientRect());
  const boxRight = labels.length && labels.every(b => b.left - g.left + b.width / 2 >= cx);
  if (!labels.length || boxRight) {
    car.style.transform = `translate(${cx - 60}px, ${cy - 17}px) rotate(${deg}deg)`;
  } else {
    car.style.transform = `translate(${cx + 2}px, ${cy - 17}px) scaleX(-1) rotate(${-deg}deg)`;
  }
}
function reveal(k, x, y) {  // show the line up to point k, plus the car's current spot
  Plotly.restyle(gd, {x: [XS.slice(0, k + 1).concat(x === undefined ? [] : [x])],
                      y: [YS.slice(0, k + 1).concat(y === undefined ? [] : [y])]}, [T]);
}
function finish() {
  if (driving) cancelAnimationFrame(driving);
  driving = null; reveal(XS.length - 1);
  at = XS.length - 1; car.classList.add('glide'); paint(at); place(XS[at], YS[at], angleAt(at));
}
function drive() {
  if (still) { car.style.opacity = 1; return finish(); }
  car.classList.remove('glide'); car.style.opacity = 1;
  const pts = XS.map((x, i) => px(x, YS[i])), cum = [0];
  for (let i = 1; i < pts.length; i++)
    cum.push(cum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
  const total = cum[cum.length - 1], ms = Math.min(3200, 900 + total * 2.2), t0 = performance.now();
  const ease = t => t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
  function step(now) {
    const d = ease(Math.min(1, (now - t0) / ms)) * total;
    let i = 0; while (i < cum.length - 2 && cum[i + 1] < d) i++;
    const f = (d - cum[i]) / Math.max(1e-6, cum[i + 1] - cum[i]);
    const x = XS[i] + (XS[i + 1] - XS[i]) * f, y = YS[i] + (YS[i + 1] - YS[i]) * f;
    reveal(i, x, y); paint(f < .5 ? i : i + 1); place(x, y, angleAt(i));
    if (d < total) driving = requestAnimationFrame(step); else finish();
  }
  driving = requestAnimationFrame(step);
}

Plotly.newPlot(gd, SPEC.data, SPEC.layout, {displayModeBar: false, responsive: true}).then(() => {
  // Slot the car between the plot and Plotly's top layer, so hover boxes always draw over it.
  const box = gd.querySelector('.svg-container'), layers = box.querySelectorAll('svg.main-svg');
  box.insertBefore(car, layers[layers.length - 1]);
  reveal(0);
  gd.on('plotly_hover', e => {
    const p = e.points.find(q => q.curveNumber === T) || e.points[0];
    if (driving) finish();
    car.classList.add('glide');
    const i = p.curveNumber === T ? p.pointIndex : at;
    at = i; paint(i);
    // Wait one frame so Plotly has drawn the box, then park clear of it.
    requestAnimationFrame(() => parkBeside(p.x, p.y, p.curveNumber === T ? angleAt(i) : 0));
  });
  new IntersectionObserver((es, ob) => {
    if (es[0].isIntersecting) { ob.disconnect(); drive(); }
  }, {threshold: .45}).observe(gd);
  document.getElementById('replay').onclick = () => { if (driving) cancelAnimationFrame(driving); drive(); };
  addEventListener('resize', () => { if (!driving) place(XS[at], YS[at], angleAt(at)); });
});
</script></body></html>"""


def race_chart(fig, xs, ys, trace: int, height: int) -> None:
    """Render fig with a car on trace `trace`, whose points are xs, ys (in order)."""
    # Room for tick labels on the left and end-of-line labels (clear of the parked car) on the right.
    margin = {**fig.layout.margin.to_plotly_json(), "l": 64, "r": 130, "b": 56}
    fig.update_layout(height=height, hovermode="x", margin=margin)
    champions = _champions(get_engine())
    html = (TEMPLATE.replace("__PJS__", get_plotlyjs_version())
            .replace("__LIV__", json.dumps([livery(int(x), champions) for x in xs]))
            .replace("__CAR__", CAR_SVG)
            .replace("__SPEC__", fig.to_json())
            .replace("__TRACE__", str(trace))
            .replace("__XS__", json.dumps([float(v) for v in xs]))
            .replace("__YS__", json.dumps([float(v) for v in ys])))
    components.html(html, height=height + 40)
