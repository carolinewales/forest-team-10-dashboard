"""A Plotly line chart with a race car on it, embedded as a small HTML frame.

The car drives along the line when the chart scrolls into view (the line draws
behind it), then jumps to whichever point the cursor is on. st.plotly_chart
can't run custom browser code, so this renders the figure with plotly.js itself.
Sandbox only.
"""

import base64
import json
from pathlib import Path

import numpy as np
import streamlit.components.v1 as components
from plotly.offline import get_plotlyjs_version

# Each car chart drives a different current team's car in its 2025 colours:
# (body, accent, glow, lettering, name on the sidepod, race number on the nose).
# The glow is the brighter colour, so dark cars still stand out.
TEAMS = {
    "McLaren": ("#FF8000", "#1E1E1E", "#FF8000", "#1E1E1E", "McLAREN", 4),
    "Aston Martin": ("#006F62", "#CEDC00", "#CEDC00", "#CEDC00", "ASTON MARTIN", 14),
    "Mercedes": ("#C8CCD2", "#00D2BE", "#00D2BE", "#111111", "MERCEDES", 63),
    "Red Bull": ("#3671C6", "#E30613", "#3671C6", "#FFFFFF", "RED BULL", 1),  # F1 graphics blue: navy vanishes on dark
}
# Optional: a team logo image here (e.g. logos/mclaren.png, logos/aston_martin.svg) replaces the
# lettering on the sidepod. Class project only; the team supplies the files.
LOGOS = Path(__file__).parent / "logos"
MIME = {".png": "image/png", ".svg": "image/svg+xml", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}

CAR_SVG = """
<svg viewBox="0 0 120 34" width="112" height="32" xmlns="http://www.w3.org/2000/svg">
  <rect x="2" y="4" width="3" height="18" rx="1" fill="#111"/>
  <rect x="0" y="2.5" width="16" height="4" rx="1" style="fill:var(--body)"/>
  <rect x="1" y="7.5" width="13" height="2.2" rx="1" style="fill:var(--accent)"/>
  <path d="M8 27 L112 27 L114 29.5 L8 29.5 Z" fill="#111"/>
  <path d="M10 26 L14 16 L34 14 L46 13 L52 8 L60 7 L64 12 L80 15 L100 19 L116 23 L118 26.5 L10 27.5 Z" style="fill:var(--body)"/>
  <path d="M30 22.5 L90 22.5 L106 24.5 L30 25.5 Z" style="fill:var(--accent)" opacity=".9"/>
  <path d="M44 13 L50 6 L56 6 L54 13 Z" fill="#0E0F13" opacity=".5"/>
  <circle cx="62" cy="9.5" r="3.4" style="fill:var(--accent)"/>
  <path d="M57 12 Q62 3.5 73 9.5" stroke="#111" stroke-width="2.2" fill="none"/>
  __BADGE__
  <text x="105" y="24.2" font-family="Titillium Web, sans-serif" font-weight="900" font-style="italic"
        font-size="6" text-anchor="middle" style="fill:var(--ink)">__NUM__</text>
  <rect x="104" y="27" width="16" height="3" rx="1" style="fill:var(--accent)"/>
  <rect x="117" y="22.5" width="2.5" height="7.5" rx="1" fill="#111"/>
  <circle cx="22" cy="26" r="7.5" fill="#0B0B0B"/><circle cx="22" cy="26" r="5.6" fill="none" stroke="#E10600" stroke-width=".9"/>
  <circle cx="22" cy="26" r="2.6" fill="#8A919C"/>
  <circle cx="96" cy="26.5" r="7" fill="#0B0B0B"/><circle cx="96" cy="26.5" r="5.2" fill="none" stroke="#E10600" stroke-width=".9"/>
  <circle cx="96" cy="26.5" r="2.4" fill="#8A919C"/>
</svg>"""


def _badge(team: str, name: str) -> str:
    """The team's logo file if one is in logos/, otherwise its name in bold italic lettering."""
    logo = next((f for f in LOGOS.glob(team.lower().replace(" ", "_") + ".*") if f.suffix.lower() in MIME), None)
    if logo:
        data = base64.b64encode(logo.read_bytes()).decode()
        return (f'<image href="data:{MIME[logo.suffix.lower()]};base64,{data}" x="36" y="14" width="50" height="8.5" '
                'preserveAspectRatio="xMidYMid meet"/>')
    return ('<text x="61" y="21" font-family="Titillium Web, sans-serif" font-weight="900" font-style="italic" '
            f'font-size="8" textLength="48" lengthAdjust="spacingAndGlyphs" text-anchor="middle" '
            f'style="fill:var(--ink)">{name}</text>')

TEMPLATE = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Titillium+Web:wght@400;600;700;900&display=swap" rel="stylesheet">
<script src="https://cdn.plot.ly/plotly-__PJS__.min.js"></script>
<style>
  html, body { margin: 0; background: transparent; overflow: hidden; font-family: 'Titillium Web', sans-serif; }
  #wrap { position: relative; padding-bottom: 40px; }
  #car { position: absolute; left: 0; top: 0; pointer-events: none; opacity: 0; __COLOURS__
         transform-origin: 108px 29px;  /* pivot on the nose, which sits on the line */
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
  return Math.max(-20, Math.min(20, a));  // tilt with the line, but never flip on its nose
}
function place(x, y, deg) {
  const [cx, cy] = px(x, y);
  car.style.transform = `translate(${cx - 108}px, ${cy - 29}px) rotate(${deg}deg)`;  // nose on the point
}
function parkBeside(x, y, deg) {
  // Pull up to the point with the nose on it, from the side away from Plotly's hover box,
  // so the car and the box never overlap.
  const [cx, cy] = px(x, y), g = gd.getBoundingClientRect();
  const labels = [...gd.querySelectorAll('.hoverlayer .hovertext')].map(l => l.getBoundingClientRect());
  const boxRight = labels.length && labels.every(b => b.left - g.left + b.width / 2 >= cx);
  // Never mirrored: the lettering on the car must stay readable.
  const left = !labels.length || boxRight ? cx - 114 : cx + 2;
  car.style.transform = `translate(${left}px, ${cy - 29}px) rotate(${deg}deg)`;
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
    const deg = Math.max(-20, Math.min(20, Math.atan2(b.y - a.y, b.x - a.x) * 180 / Math.PI));
    car.style.transform = `translate(${pt.x + L._size.l - 108}px, ${pt.y + L._size.t - 29}px) rotate(${deg}deg)`;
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
    body, accent, glow, ink, name, number = TEAMS[team]
    # Glow look: straight lines, the traced line in the team colour fading to clear below it.
    old = fig.data[trace].line.color
    main = fig.data[trace]
    main.line.color, main.line.width = glow, 3
    if main.fill:
        rgb = tuple(int(glow[i:i + 2], 16) for i in (1, 3, 5))
        main.fillgradient = {"type": "vertical",
                             "colorscale": [[0, f"rgba{(*rgb, 0)}"], [1, f"rgba{(*rgb, 0.28)}"]]}
    for a in fig.layout.annotations:  # the traced line's end label follows its new colour
        if old and a.font.color == old:
            a.font.color = glow
    # Axes that stand out: bright, larger labels on a solid axis line with ticks.
    axis = {"tickfont": {"color": "#F2F3F5", "size": 13}, "showline": True, "linecolor": "#7A818C",
            "linewidth": 1.5, "ticks": "outside", "tickcolor": "#7A818C", "ticklen": 6}
    fig.update_xaxes(**axis)
    fig.update_yaxes(**axis, gridcolor="rgba(255,255,255,0.10)", griddash="dot")
    # The traced line's average over the range, labelled in a team-colour tag (every car chart has one).
    avg = float(np.mean(ys))
    fig.add_hline(y=avg, line={"color": "#F2F3F5", "dash": "dash", "width": 1.6})
    fig.add_annotation(x=0, xref="paper", y=avg, text=f"<b>AVG {avg:.1%}</b>", showarrow=False, xanchor="left",
                       yshift=11, bgcolor="#0E0F13", bordercolor=glow, borderwidth=1.5, borderpad=3,
                       font={"color": "#F2F3F5", "size": 11})
    fig.update_layout(hoverlabel_bordercolor=glow)
    html = (TEMPLATE.replace("__PJS__", get_plotlyjs_version())
            .replace("__GLOW__", glow)
            .replace("__COLOURS__", f"--body: {body}; --accent: {accent}; --glow: {glow}aa; --ink: {ink};")
            .replace("__CAR__", CAR_SVG.replace("<svg ", f'<svg aria-label="{team} car" ', 1)
                     .replace("__BADGE__", _badge(team, name)).replace("__NUM__", str(number)))
            .replace("__SPEC__", fig.to_json())
            .replace("__TRACE__", str(trace))
            .replace("__XS__", json.dumps([float(v) for v in xs]))
            .replace("__YS__", json.dumps([float(v) for v in ys])))
    components.html(html, height=height + 40)
