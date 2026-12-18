/*
 * Ambient life for the scene: day/dusk/night crossfade, clouds + rain/snow, spinning
 * turbine rotors, chimney smoke, water glints, waterfall streaks and glowing windows.
 * All positions come from scene.json "features" (percent of the image).
 */
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const POWER = { W: 1, kW: 1e3, MW: 1e6, GW: 1e9 };

// deterministic pseudo random so layouts do not jump between rebuilds
const rng = (seed) => () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;

const inPoly = ([x, y], poly) => {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const [xi, yi] = poly[i], [xj, yj] = poly[j];
    if ((yi > y) !== (yj > y) && x < ((xj - xi) * (y - yi)) / (yj - yi) + xi) inside = !inside;
  }
  return inside;
};

const CLOUDY = { cloudy: 0.75, fog: 0.85, rainy: 0.8, pouring: 0.9, snowy: 0.75, "snowy-rainy": 0.8,
  "lightning-rainy": 0.9, lightning: 0.7, hail: 0.85, partlycloudy: 0.35, windy: 0.2, "windy-variant": 0.4 };

export class Ambient {
  constructor(card) { this.card = card; this.state = {}; }

  /** Build static ambient DOM. `svg` is the ambient <g>, `overlay` an absolutely positioned div. */
  build({ svg, overlay, stack, features = {}, images = {}, config = {} }) {
    this.cfg = config;
    this.features = features;
    this.svg = svg; this.overlay = overlay; this.stack = stack;
    this.state = {};
    const vb = this.card._vb();
    const P = (p) => this.card._pt(p);
    const H = vb[1];
    let html = "";

    // --- water glints, clipped to each detected water polygon ---
    (features.water || []).forEach((poly, wi) => {
      if (config.water === false || poly.length < 3) return;
      const pts = poly.map(P).map((p) => p.join(",")).join(" ");
      html += `<clipPath id="wclip${wi}"><polygon points="${pts}"/></clipPath><g clip-path="url(#wclip${wi})" class="water">`;
      const xs = poly.map((p) => p[0]), ys = poly.map((p) => p[1]);
      const [x1, x2, y1, y2] = [Math.min(...xs), Math.max(...xs), Math.min(...ys), Math.max(...ys)];
      const rand = rng(97 + wi * 13);
      let n = 0;
      for (let k = 0; k < 400 && n < 34; k++) {
        const p = [x1 + rand() * (x2 - x1), y1 + rand() * (y2 - y1)];
        if (!inPoly(p, poly)) continue;
        const [x, y] = P(p);
        const len = 2 + rand() * 6;
        html += `<line class="glint" x1="${x - len}" y1="${y}" x2="${x + len}" y2="${y}"
          style="animation-delay:-${(rand() * 6).toFixed(2)}s;animation-duration:${(3 + rand() * 4).toFixed(2)}s"/>`;
        n++;
      }
      html += `<rect class="sheen" x="${P([x1, 0])[0]}" y="${P([0, y1])[1]}" width="${P([x2 - x1, 0])[0]}" height="${P([0, y2 - y1])[1]}"/></g>`;
    });

    // --- waterfalls: falling streaks + mist ---
    (features.waterfalls || []).forEach(([x1, y1, x2, y2], i) => {
      if (config.water === false) return;
      const [a, b] = [P([x1, y1]), P([x2, y2])];
      const rand = rng(31 + i);
      html += `<g class="fall">`;
      for (let k = 0; k < 14; k++) {
        const x = a[0] + (b[0] - a[0]) * (0.08 + 0.84 * rand());
        html += `<line x1="${x}" y1="${a[1]}" x2="${x}" y2="${b[1]}" style="animation-delay:-${(rand() * 1.2).toFixed(2)}s;stroke-dasharray:${(6 + rand() * 10).toFixed(1)} ${(10 + rand() * 14).toFixed(1)}"/>`;
      }
      for (let k = 0; k < 4; k++) {
        const x = a[0] + (b[0] - a[0]) * (0.2 + 0.6 * rand());
        html += `<circle class="mist" cx="${x}" cy="${b[1]}" r="${(b[0] - a[0]) * 0.18}" style="animation-delay:-${(k * 0.9).toFixed(1)}s"/>`;
      }
      html += `</g>`;
    });

    // --- window glow (night / dusk) ---
    html += `<g class="windows">${(features.windows || []).map((w) => {
      const [x, y] = P(w);
      return `<circle cx="${x}" cy="${y}" r="${H * 0.022}" fill="url(#winglow)"/>`;
    }).join("")}</g>`;

    // --- smoke / steam from chimneys ---
    html += `<g class="smoke">`;
    (features.chimneys || []).forEach((c, i) => {
      if (config.smoke === false) return;
      const [x, y] = P(c);
      for (let k = 0; k < 7; k++) {
        html += `<circle class="puff" cx="${x}" cy="${y}" r="${H * 0.012}" fill="url(#puff)"
          style="animation-delay:-${((k * 7) / 7 + i * 0.37).toFixed(2)}s"/>`;
      }
    });
    html += `</g>`;

    // --- turbine rotors ---
    html += `<g class="rotors">`;
    if (!features.static_parts && config.turbines !== false) {
      (features.turbines || []).forEach((t, i) => {
        const [x, y] = P(t.hub);
        const r = (t.r / 100) * H;
        const w = r * 0.075;
        const blade = `<path d="M${-w * 0.55},0 C${-w},${-r * 0.3} ${-w * 0.35},${-r * 0.8} 0,${-r} C${w * 0.25},${-r * 0.75} ${w * 0.9},${-r * 0.3} ${w * 0.55},0 Z"/>`;
        html += `<g transform="translate(${x},${y}) scale(${config.rotor_squash ?? 0.92},1)">
          <g class="rotor" style="animation-delay:-${(i * 0.73).toFixed(2)}s">
            ${blade}<g transform="rotate(120)">${blade}</g><g transform="rotate(240)">${blade}</g>
          </g><circle r="${w * 1.25}" class="hub"/></g>`;
      });
    }
    html += `</g>`;
    svg.innerHTML = html;

    // --- cloud + precipitation overlay (HTML, cheap CSS animation) ---
    const rand = rng(7);
    overlay.innerHTML = `
      <div class="clouds">${[0, 1, 2, 3, 4].map((k) =>
        `<i style="top:${(rand() * 18).toFixed(1)}%;width:${(30 + rand() * 25).toFixed(0)}%;animation-delay:-${(k * 22).toFixed(0)}s;animation-duration:${(90 + rand() * 60).toFixed(0)}s"></i>`).join("")}</div>
      <div class="precip">${Array.from({ length: 70 }, () =>
        `<b style="left:${(rand() * 100).toFixed(1)}%;animation-delay:-${(rand() * 8).toFixed(2)}s;animation-duration:${(5 + rand() * 4).toFixed(2)}s;--drift:${(rand() * 4 - 2).toFixed(1)}cqw"></b>`).join("")}</div>
      <div class="tint"></div>`;

    // fallback images: relight the day picture with filters when variants are missing
    const day = images.day;
    this.stack.innerHTML = `
      <img class="l-day" src="${day}" alt="">
      <img class="l-dusk ${images.dusk ? "" : "fake-dusk"}" src="${images.dusk || day}" alt="">
      <img class="l-night ${images.night ? "" : "fake-night"}" src="${images.night || day}" alt="">`;
    return this.stack.querySelector(".l-day");
  }

  _num(entity) {
    const s = entity && this.card._hass?.states?.[entity];
    if (!s) return { v: NaN };
    return { v: parseFloat(s.state), unit: s.attributes.unit_of_measurement || "", s };
  }

  update(hass) {
    if (!this.stack) return;
    const cfg = this.cfg || {};
    const host = this.card.shadowRoot.querySelector(".scene");

    // ---- sun ----
    let elev = cfg.elevation;
    if (elev === undefined) {
      const sun = hass.states[cfg.sun_entity || "sun.sun"];
      elev = sun ? parseFloat(sun.attributes.elevation) : NaN;
      if (isNaN(elev)) {
        const h = new Date().getHours() + new Date().getMinutes() / 60;
        elev = 50 * Math.sin(((h - 6) / 12) * Math.PI) - 10;
      }
    }
    const wDay = clamp(elev / 10), wNight = clamp(-elev / 8);
    const wDusk = 1 - wDay - wNight;
    const dusk = this.stack.querySelector(".l-dusk"), night = this.stack.querySelector(".l-night");
    dusk.style.opacity = (1 - wDay).toFixed(3);
    night.style.opacity = (wDay < 1 ? wNight / (1 - wDay) : 0).toFixed(3);
    host.style.setProperty("--night", wNight.toFixed(3));
    host.style.setProperty("--dusk", wDusk.toFixed(3));
    host.style.setProperty("--light", (0.35 + 0.65 * wDay + 0.35 * wDusk).toFixed(3));

    // ---- clouds / weather ----
    let overcast = 0, precip = "";
    const weather = cfg.weather_entity && hass.states[cfg.weather_entity];
    if (weather) {
      overcast = CLOUDY[weather.state] ?? 0;
      if (/snow|hail/.test(weather.state)) precip = "snow";
      else if (/rain|pouring/.test(weather.state)) precip = "rain";
    }
    if (cfg.light_entity && elev > 3) {
      const { v } = this._num(cfg.light_entity);
      const expected = (cfg.light_max || 1000) * Math.max(0.08, Math.sin((elev * Math.PI) / 180));
      if (!isNaN(v)) overcast = Math.max(overcast, clamp(1 - v / expected));
    }
    if (cfg.overcast !== undefined) overcast = cfg.overcast;
    if (cfg.precipitation !== undefined) precip = cfg.precipitation;
    host.style.setProperty("--overcast", overcast.toFixed(3));
    host.dataset.precip = precip;

    // ---- wind: rotor speed + smoke drift ----
    let rpm = cfg.rpm;
    if (rpm === undefined) {
      const { v, unit } = this._num(cfg.wind_entity);
      if (!isNaN(v) && POWER[unit]) {
        const frac = clamp((v * POWER[unit]) / ((cfg.wind_max || 16000) * 1e6));
        rpm = frac < 0.02 ? 0 : 5 + 11 * frac;
      } else if (!isNaN(v)) {
        const ms = unit === "km/h" ? v / 3.6 : v;
        rpm = ms < 2.5 ? 0 : clamp(3 + ms * 1.1, 0, 17);
      } else rpm = 9;
      this.windMs = isNaN(v) || POWER[unit] ? 4 : unit === "km/h" ? v / 3.6 : v;
    }
    const rq = Math.round(rpm);
    if (rq !== this.state.rpm) {
      this.state.rpm = rq;
      host.style.setProperty("--rotor", rq ? `${(60 / rq / (cfg.speedup || 1)).toFixed(2)}s` : "0s");
      host.classList.toggle("calm", !rq);
    }
    host.style.setProperty("--drift", `${clamp(this.windMs ?? 4, 0, 15) * 0.5}`);
  }
}

export const AMBIENT_DEFS = `
  <radialGradient id="puff"><stop offset="0" stop-color="#fff" stop-opacity=".95"/><stop offset=".6" stop-color="#f1f4f8" stop-opacity=".55"/><stop offset="1" stop-color="#e8edf3" stop-opacity="0"/></radialGradient>
  <radialGradient id="winglow"><stop offset="0" stop-color="#ffd27a" stop-opacity=".95"/><stop offset=".4" stop-color="#ffb347" stop-opacity=".35"/><stop offset="1" stop-color="#ff9a1f" stop-opacity="0"/></radialGradient>
`;

export const AMBIENT_CSS = `
  .stack { position: absolute; inset: 0; overflow: hidden;
           filter: saturate(calc(1 - var(--overcast, 0) * .38)) brightness(calc(1 - var(--overcast, 0) * .14)) contrast(calc(1 - var(--overcast, 0) * .08));
           transition: filter 4s; }
  .stack img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; display: block; transition: opacity 6s linear; }
  .stack .l-dusk, .stack .l-night { opacity: 0; }
  .fake-dusk { filter: sepia(.45) saturate(1.5) hue-rotate(-18deg) brightness(.9); }
  .fake-night { filter: brightness(.32) saturate(.55) hue-rotate(195deg) contrast(1.1); }

  svg .ambient { filter: brightness(var(--light, 1)); }
  .glint { stroke: #fff; stroke-width: 1; stroke-linecap: round; opacity: 0; animation: twinkle 4s ease-in-out infinite; }
  @keyframes twinkle { 0%, 100% { opacity: 0; transform: translateX(0) } 45% { opacity: calc(.5 - var(--overcast, 0) * .35) } 90% { opacity: 0; transform: translateX(6px) } }
  .sheen { fill: url(#sheen); opacity: .0; }
  .fall line { stroke: rgba(255,255,255,.85); stroke-width: 1.6; stroke-linecap: round; animation: fall .9s linear infinite; opacity: calc(1 - var(--night, 0) * .7); }
  @keyframes fall { to { stroke-dashoffset: -40; } }
  .mist { fill: url(#puff); opacity: .5; animation: mist 3.6s ease-in-out infinite; transform-box: fill-box; transform-origin: center; }
  @keyframes mist { 50% { opacity: .85; transform: scale(1.35) translateY(-3px); } }
  .windows circle { opacity: calc(var(--night, 0) * .95 + var(--dusk, 0) * .45); mix-blend-mode: screen; transition: opacity 6s; }
  .puff { opacity: 0; transform-box: fill-box; transform-origin: center; animation: puff 7s linear infinite; }
  @keyframes puff {
    0% { opacity: 0; transform: translate(0, 0) scale(.5); }
    12% { opacity: .75; }
    100% { opacity: 0; transform: translate(calc(var(--drift, 2) * 9px), -70px) scale(4.2); }
  }
  .rotor { animation: spin var(--rotor, 6s) linear infinite; }
  .calm .rotor { animation-play-state: paused; }
  .rotor path { fill: #f7f9fb; stroke: rgba(90, 105, 125, .45); stroke-width: .6; }
  .hub { fill: #eef2f6; stroke: rgba(90,105,125,.5); stroke-width: .6; }
  @keyframes spin { to { transform: rotate(360deg); } }

  .ambient-overlay { position: absolute; inset: 0; pointer-events: none; overflow: hidden; }
  .clouds { position: absolute; inset: 0; opacity: calc(var(--overcast, 0) * .9); transition: opacity 4s; }
  .clouds i { position: absolute; left: -60%; height: 22%; border-radius: 50%;
              background: radial-gradient(closest-side, rgba(235,240,246,.75), rgba(235,240,246,0));
              animation: drift 120s linear infinite; filter: blur(6px); }
  @keyframes drift { to { transform: translateX(260%); } }
  .tint { position: absolute; inset: 0; background: linear-gradient(180deg, rgba(120,135,155,.35), rgba(120,135,155,.08));
          opacity: calc(var(--overcast, 0) * .8); mix-blend-mode: multiply; transition: opacity 4s; }
  .precip { position: absolute; inset: 0; display: none; }
  [data-precip="snow"] .precip, [data-precip="rain"] .precip { display: block; }
  .precip b { position: absolute; top: -4%; width: .35cqw; height: .35cqw; border-radius: 50%; background: rgba(255,255,255,.9);
              animation: snow 7s linear infinite; }
  [data-precip="rain"] .precip b { width: 1px; height: 2.2cqw; border-radius: 0; background: rgba(210,225,245,.55); animation-duration: .9s !important; }
  @keyframes snow { to { transform: translate(var(--drift, 0), 62cqw); } }
`;
