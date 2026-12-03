"""A Plotly line chart with a race car on it, embedded as a small HTML frame.

The car drives along the line when the chart scrolls into view (the line draws
behind it), then jumps to whichever point the cursor is on. st.plotly_chart
can't run custom browser code, so this renders the figure with plotly.js itself.
Sandbox only.
"""

import base64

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
<svg viewBox="0 0 200 56" width="78" height="22" xmlns="http://www.w3.org/2000/svg">
  <path d="M8 40 L26 37 L28 50 L10 50 Z" fill="#3A3E47"/>
  <path d="M20 47 L186 47 L188 50 L20 50 Z" fill="#3A3E47"/>
  <path d="M48 46.5 L148 46.5" style="stroke:var(--accent)" stroke-width=".8"/>
  <path d="M26 16.5 Q30 22 36 26" stroke="#3A3E47" stroke-width="2" fill="none"/>
  <path d="M5 5 L13 5 L13 39 L8 39 Z" fill="#3A3E47"/>
  <rect x="3" y="7" width="30" height="5" rx="1.5" style="fill:var(--body)"/>
  <rect x="5" y="13.5" width="27" height="3" rx="1.2" style="fill:var(--accent)"/>
  <rect x="11" y="31" width="16" height="2" rx="1" fill="#3A3E47"/>
  <path d="M50 32 L38 37 M50 38 L38 42" stroke="#3A3E47" stroke-width="1.3"/>
  <path d="M22 40 L26 31 Q36 25 66 21 L82 11 Q88 8 94 9 L99 16 L106 20 Q122 21 134 25 L172 33 Q186 36 193 40
           L192 43.5 L148 44 L130 42.5 L68 43.5 L48 44 Z" style="fill:var(--body)"/>
  <path d="M30 29 L82 13 L84 16 L34 31 Z" fill="#000" opacity=".18"/>
  <path d="M46 31 l6 -2 M50 32 l6 -2 M54 33 l6 -2" stroke="#000" stroke-opacity=".35" stroke-width=".8"/>
  <path d="M58 30 Q96 24.5 138 28 L138 30.2 Q96 27 58 32.3 Z" style="fill:var(--accent)"/>
  <path d="M70 39 Q100 36 130 38.5 L130 42.5 L70 43.5 Z" fill="#000" opacity=".35"/>
  <path d="M85 10.5 L93 10 L92.5 14.5 L86 15 Z" fill="#0B0B0B"/>
  <rect x="87" y="6.5" width="5" height="2" rx=".6" style="fill:var(--accent)"/>
  <circle cx="108" cy="16.5" r="4.4" style="fill:var(--accent)"/>
  <path d="M109 15 h4 v2.2 h-4.4 z" fill="#0B0B0B"/>
  <path d="M96 18 Q104 7.5 124 19.5" stroke="#3A3E47" stroke-width="2.6" fill="none" stroke-linecap="round"/>
  <path d="M104.5 11.5 L107 19" stroke="#3A3E47" stroke-width="2"/>
  <path d="M122 20 l5 -2.5 h3 v2.5 h-3 z" fill="#3A3E47"/>
  __BADGE__
  <path d="M140 31 L160 38 M140 37 L160 43 M146 34 L161 40" stroke="#3A3E47" stroke-width="1.3"/>
  <text x="179" y="39.6" font-family="Titillium Web, sans-serif" font-weight="900" font-style="italic"
        font-size="7" text-anchor="middle" style="fill:var(--ink)">__NUM__</text>
  <path d="M146 48 L196 47.5 L196 50.5 L146 51 Z" fill="#3A3E47"/>
  <path d="M152 44.5 L195 43 L195 45.5 L152 46.8 Z" style="fill:var(--accent)"/>
  <path d="M193 37 L199 37 L199 51 L192 51 Z" style="fill:var(--body)"/>
  <circle cx="36" cy="41" r="12.5" fill="#101114"/>
  <circle cx="36" cy="41" r="9.6" fill="none" stroke="#E10600" stroke-width="1.3"/>
  <circle cx="36" cy="41" r="6.8" fill="#2A2D33"/>
  <path d="M36 34.5 V47.5 M29.5 41 H42.5 M31.4 36.4 L40.6 45.6 M40.6 36.4 L31.4 45.6" stroke="#55595F" stroke-width=".9"/>
  <circle cx="36" cy="41" r="2" fill="#8A919C"/>
  <circle cx="162" cy="42" r="11.5" fill="#101114"/>
  <circle cx="162" cy="42" r="8.8" fill="none" stroke="#E10600" stroke-width="1.2"/>
  <circle cx="162" cy="42" r="6.2" fill="#2A2D33"/>
  <path d="M162 36 V48 M156 42 H168 M157.8 37.8 L166.2 46.2 M166.2 37.8 L157.8 46.2" stroke="#55595F" stroke-width=".9"/>
  <circle cx="162" cy="42" r="1.8" fill="#8A919C"/>
</svg>"""


def _badge(team: str, name: str) -> str:
    """The team's logo file if one is in logos/, otherwise its name in bold italic lettering."""
    logo = next((f for f in LOGOS.glob(team.lower().replace(" ", "_") + ".*") if f.suffix.lower() in MIME), None)
    if logo:
        data = base64.b64encode(logo.read_bytes()).decode()
        return (f'<image href="data:{MIME[logo.suffix.lower()]};base64,{data}" x="72" y="29" width="56" height="9" '
                'preserveAspectRatio="xMidYMid meet"/>')
    return ('<text x="100" y="37.5" font-family="Titillium Web, sans-serif" font-weight="900" font-style="italic" '
            f'font-size="9.5" textLength="54" lengthAdjust="spacingAndGlyphs" text-anchor="middle" '
            f'style="fill:var(--ink)">{name}</text>')

TEMPLATE = """<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Titillium+Web:wght@400;600;700;900&display=swap" rel="stylesheet">
<script src="https://cdn.plot.ly/plotly-__PJS__.min.js"></script>
<style>
  html, body { margin: 0; background: transparent; overflow: hidden; font-family: 'Titillium Web', sans-serif; }
  #wrap { position: relative; }
  #car { position: absolute; left: 0; top: 0; pointer-events: none; opacity: 0; __COLOURS__
         transform-origin: 78px 20px;  /* pivot on the nose, which sits on the line */
         filter: drop-shadow(0 0 6px var(--glow)) drop-shadow(0 2px 2px #000); will-change: transform; }
  .nsewdrag { cursor: crosshair !important; }  /* small cross pointer over the plot */
  #car.exit { transition: transform 1.1s cubic-bezier(.55,0,1,.45), opacity 1.1s ease-in; }
</style></head><body>
<div id="wrap"><div id="chart"></div><div id="car">__CAR__</div></div>
<script>
const SPEC = __SPEC__, T = __TRACE__, GLOW = '__GLOW__';
const gd = document.getElementById('chart'), car = document.getElementById('car');
const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
let driving = null, lastY = 0;
const WHEELBASE = 64;  // px from the rear tyre's contact patch to the front wing tip, at the car's drawn size

// The traced line and its fill, as Plotly drew them, so the car follows the real path.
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
function finish() {  // line fully drawn; the car drives off the right edge and is gone
  driving = null;
  const p = part('path.js-line'), fp = part('path.js-fill');
  if (p) { p.style.strokeDasharray = ''; p.style.strokeDashoffset = ''; }
  if (fp) fp.style.clipPath = '';
  if (still || !car.isConnected) return car.remove();
  car.classList.add('exit');
  void car.offsetWidth;  // let the browser apply the exit transition before the car moves, or it just vanishes
  car.style.transform = `translate(${gd.clientWidth + 40}px, ${lastY}px) rotate(0deg)`;
  car.style.opacity = 0;
  setTimeout(() => car.remove(), 1200);
}
function drive() {
  const p = part('path.js-line');
  if (still || !p) return finish();
  const L = gd._fullLayout, len = hide(0);
  const ms = Math.min(6000, 2000 + len * 3.5), t0 = performance.now();
  const ease = t => t < .5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2;
  function step(now) {
    const d = ease(Math.min(1, (now - t0) / ms)) * len;
    hide(d);
    // Front wing on the line at the tip, rear wheel on the line WHEELBASE px back along it:
    // the car's angle is the chord between those two contact points, so the whole car rides the line.
    const pt = p.getPointAtLength(d);
    // Walk back along the line until the straight-line gap equals the wheelbase (a bent line is longer than its chord).
    let s = d - WHEELBASE, back = p.getPointAtLength(Math.max(0, s));
    while (s > 0 && Math.hypot(pt.x - back.x, pt.y - back.y) < WHEELBASE) { s -= 1; back = p.getPointAtLength(Math.max(0, s)); }
    const ahead = d > WHEELBASE ? pt : p.getPointAtLength(Math.min(len, WHEELBASE));  // start: aim down the first stretch
    const deg = Math.max(-70, Math.min(70, Math.atan2(ahead.y - back.y, ahead.x - back.x) * 180 / Math.PI));
    lastY = pt.y + L._size.t - 20;
    car.style.transform = `translate(${pt.x + L._size.l - 78}px, ${lastY}px) rotate(${deg}deg)`;
    car.style.opacity = 1;  // only once it is on the line, never at the corner first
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
  new IntersectionObserver((es, ob) => {  // drives once, the first time the chart scrolls into view
    if (es[0].isIntersecting) { ob.disconnect(); drive(); }
  }, {threshold: .45}).observe(gd);
});
</script></body></html>"""


def race_chart(fig, xs, ys, trace: int, height: int, team: str) -> None:
    """Render fig with `team`'s car (a key of TEAMS) driving once along trace `trace`; ys gives its average."""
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
    # No zoom or pan: the axes are fixed (the pointer stays a small cross, set in the page CSS).
    fig.update_xaxes(**axis, fixedrange=True)
    fig.update_yaxes(**axis, fixedrange=True, gridcolor="rgba(255,255,255,0.10)", griddash="dot")
    fig.update_layout(dragmode=False)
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
            .replace("__TRACE__", str(trace)))
    components.html(html, height=height + 4)
