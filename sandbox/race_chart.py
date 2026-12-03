"""A Plotly line chart with a race car on it, embedded as a small HTML frame.

The car drives along the line when the chart scrolls into view (the line draws
behind it), then jumps to whichever point the cursor is on. st.plotly_chart
can't run custom browser code, so this renders the figure with plotly.js itself.
Sandbox only.
"""

import json

import streamlit.components.v1 as components
from plotly.offline import get_plotlyjs_version

# Each car chart drives a different current team's car, in its 2025 colours (no logos):
# (body, accent, glow). The glow is the brighter colour, so dark cars still stand out.
TEAMS = {
    "McLaren": ("#FF8000", "#1E1E1E", "#FF8000"),
    "Aston Martin": ("#006F62", "#CEDC00", "#CEDC00"),
    "Mercedes": ("#C8CCD2", "#00D2BE", "#00D2BE"),
    "Red Bull": ("#3671C6", "#E30613", "#3671C6"),  # F1 graphics blue: the car's navy vanishes on dark
}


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
  #car { position: absolute; left: 0; top: 0; pointer-events: none; opacity: 0; __COLOURS__
         filter: drop-shadow(0 0 6px var(--glow)) drop-shadow(0 2px 2px #000); will-change: transform; }
  #car.glide { transition: transform .35s cubic-bezier(.2,.9,.2,1); }
  #replay { position: absolute; right: 70px; bottom: 4px; background: #E10600; color: #fff; border: 0;
            font: 700 12px 'Titillium Web', sans-serif; letter-spacing: .12em; padding: 6px 12px;
            border-radius: 3px; cursor: pointer; }
  #replay:hover { background: #ff2a1f; }
</style></head><body>
<div id="wrap"><div id="chart"></div><div id="car">__CAR__</div>
<button id="replay">&#9654;&nbsp; REPLAY</button></div>
<script>
const SPEC = __SPEC__, T = __TRACE__, XS = __XS__, YS = __YS__, GLOW = '__GLOW__';
const gd = document.getElementById('chart'), car = document.getElementById('car');
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
let driving = null, at = XS.length - 1;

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
// The traced line and its fill, as Plotly drew them (curved, so the car follows the real path).
function part(cls) { const tr = gd.querySelectorAll('.scatterlayer .trace')[T]; return tr && tr.querySelector(cls); }
function decorate() { const p = part('path.js-line'); if (p) p.style.filter = 'drop-shadow(0 0 5px ' + GLOW + ')'; }
function hide(d) {  // draw the line up to length d, and the fill only up to the car
  const p = part('path.js-line'), fp = part('path.js-fill');
  if (!p) return 0;
  const len = p.getTotalLength();
  p.style.strokeDasharray = len; p.style.strokeDashoffset = Math.max(0, len - d);
  if (fp) {
    const bb = fp.getBBox(), x = p.getPointAtLength(Math.min(d, len)).x;
    fp.style.clipPath = `inset(-20px ${Math.max(0, bb.x + bb.width - x)}px -20px -20px)`;
  }
  return len;
}
function finish() {
  if (driving) cancelAnimationFrame(driving);
  driving = null;
  const p = part('path.js-line'), fp = part('path.js-fill');
  if (p) { p.style.strokeDasharray = ''; p.style.strokeDashoffset = ''; }
  if (fp) fp.style.clipPath = '';
  at = XS.length - 1; car.classList.add('glide'); place(XS[at], YS[at], angleAt(at));
}
function drive() {
  if (still) { car.style.opacity = 1; return finish(); }
  const p = part('path.js-line');
  if (!p) { car.style.opacity = 1; return finish(); }
  car.classList.remove('glide'); car.style.opacity = 1;
  const L = gd._fullLayout, len = hide(0);
  const ms = Math.min(6000, 2000 + len * 3.5), t0 = performance.now();
  const ease = t => t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
  function step(now) {
    const d = ease(Math.min(1, (now - t0) / ms)) * len;
    hide(d);
    const a = p.getPointAtLength(Math.max(0, d - 2)), b = p.getPointAtLength(Math.min(len, d + 2));
    const pt = p.getPointAtLength(d);
    const deg = Math.max(-35, Math.min(35, Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI));
    car.style.transform = `translate(${pt.x + L._size.l - 29}px, ${pt.y + L._size.t - 17}px) rotate(${deg}deg)`;
    if (d < len) driving = requestAnimationFrame(step); else finish();
  }
  driving = requestAnimationFrame(step);
}

Plotly.newPlot(gd, SPEC.data, SPEC.layout, {displayModeBar: false, responsive: true}).then(() => {
  // Slot the car between the plot and Plotly's top layer, so hover boxes always draw over it.
  const box = gd.querySelector('.svg-container'), layers = box.querySelectorAll('svg.main-svg');
  box.insertBefore(car, layers[layers.length - 1]);
  decorate(); if (!still) hide(0);
  gd.on('plotly_afterplot', decorate);  // Plotly redraws the line on resize
  gd.on('plotly_hover', e => {
    const p = e.points.find(q => q.curveNumber === T) || e.points[0];
    if (driving) finish();
    car.classList.add('glide');
    const i = p.curveNumber === T ? p.pointIndex : at;
    at = i;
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


def race_chart(fig, xs, ys, trace: int, height: int, team: str) -> None:
    """Render fig with `team`'s car (a key of TEAMS) on trace `trace`, whose points are xs, ys (in order)."""
    # Room for tick labels on the left and end-of-line labels (clear of the parked car) on the right.
    margin = {**fig.layout.margin.to_plotly_json(), "l": 64, "r": 130, "b": 56}
    fig.update_layout(height=height, hovermode="x", margin=margin)
    body, accent, glow = TEAMS[team]
    # Smooth-glow look: curved lines, the traced line in the team colour fading to clear below it.
    old = fig.data[trace].line.color
    for tr in fig.data:
        if tr.type == "scatter":
            tr.line.shape, tr.line.smoothing = "spline", 0.9
    main = fig.data[trace]
    main.line.color, main.line.width = glow, 3
    if main.fill:
        rgb = tuple(int(glow[i:i + 2], 16) for i in (1, 3, 5))
        main.fillgradient = {"type": "vertical",
                             "colorscale": [[0, f"rgba{(*rgb, 0)}"], [1, f"rgba{(*rgb, 0.28)}"]]}
    for a in fig.layout.annotations:  # the traced line's end label follows its new colour
        if old and a.font.color == old:
            a.font.color = glow
    fig.update_yaxes(gridcolor="rgba(255,255,255,0.06)", griddash="dot")
    fig.update_layout(hoverlabel_bordercolor=glow)
    html = (TEMPLATE.replace("__PJS__", get_plotlyjs_version())
            .replace("__GLOW__", glow)
            .replace("__COLOURS__", f"--body: {body}; --accent: {accent}; --glow: {glow}aa;")
            .replace("__CAR__", CAR_SVG.replace("<svg ", f'<svg aria-label="{team} car" ', 1))
            .replace("__SPEC__", fig.to_json())
            .replace("__TRACE__", str(trace))
            .replace("__XS__", json.dumps([float(v) for v in xs]))
            .replace("__YS__", json.dumps([float(v) for v in ys])))
    components.html(html, height=height + 40)
