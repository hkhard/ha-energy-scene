/*
 * Automatic layout: turn scene.json (detected features + chosen entities + Sweden grid
 * sensors) into card nodes and flows, so the card works with zero YAML.
 */

export const FLAGS = {
  NO: `<svg viewBox="0 0 22 16"><rect width="22" height="16" fill="#ba0c2f"/><rect x="6" width="4" height="16" fill="#fff"/><rect y="6" width="22" height="4" fill="#fff"/><rect x="7" width="2" height="16" fill="#00205b"/><rect y="7" width="22" height="2" fill="#00205b"/></svg>`,
  FI: `<svg viewBox="0 0 18 11"><rect width="18" height="11" fill="#fff"/><rect x="5" width="3" height="11" fill="#002f6c"/><rect y="4" width="18" height="3" fill="#002f6c"/></svg>`,
  DK: `<svg viewBox="0 0 37 28"><rect width="37" height="28" fill="#c8102e"/><rect x="12" width="4" height="28" fill="#fff"/><rect y="12" width="37" height="4" fill="#fff"/></svg>`,
  DE: `<svg viewBox="0 0 5 3"><rect width="5" height="1" fill="#000"/><rect y="1" width="5" height="1" fill="#dd0000"/><rect y="2" width="5" height="1" fill="#ffce00"/></svg>`,
  PL: `<svg viewBox="0 0 8 5"><rect width="8" height="2.5" fill="#fff"/><rect y="2.5" width="8" height="2.5" fill="#dc143c"/></svg>`,
  LT: `<svg viewBox="0 0 5 3"><rect width="5" height="1" fill="#fdb913"/><rect y="1" width="5" height="1" fill="#006a44"/><rect y="2" width="5" height="1" fill="#c1272d"/></svg>`,
  SE: `<svg viewBox="0 0 16 10"><rect width="16" height="10" fill="#006aa7"/><rect x="5" width="2" height="10" fill="#fecc00"/><rect y="4" width="16" height="2" fill="#fecc00"/></svg>`,
};

const NAMES = {
  sv: { NO: "Norge", FI: "Finland", DK: "Danmark", DE: "Tyskland", PL: "Polen", LT: "Litauen",
        wind: "Vindkraft", hydro: "Vattenkraft", nuclear: "Kärnkraft", other: "Värme, sol & övrigt",
        share: "av produktionen", solar: "Solceller", home: "Hemma", car: "Bilen", battery: "Batteri",
        buys: "Köper", sells: "Säljer", charging: "Laddar", price: "Spotpris", weather: "Ute",
        mix: "Energislag just nu", system: "Sveriges elsystem just nu", production: "produktion",
        consumption: "förbrukning", export: "export", import: "import", net_export: "nettoexport",
        fossil_free: " fossilfritt", wind_share: " vind", borders: "Utlandsförbindelser" },
  en: { NO: "Norway", FI: "Finland", DK: "Denmark", DE: "Germany", PL: "Poland", LT: "Lithuania",
        wind: "Wind", hydro: "Hydro", nuclear: "Nuclear", other: "CHP, solar & other",
        share: "of production", solar: "Solar", home: "Home", car: "Car", battery: "Battery",
        buys: "Buying", sells: "Selling", charging: "Charging", price: "Spot price", weather: "Outside",
        mix: "Energy mix now", system: "Sweden's power system now", production: "production",
        consumption: "consumption", export: "export", import: "import", net_export: "net export",
        fossil_free: " fossil free", wind_share: " wind", borders: "Interconnectors" },
};

export const COLORS = { wind: "#26c6da", hydro: "#448aff", nuclear: "#ab47bc", other: "#ff7043",
  solar: "#ffca28", grid: "#ef5350", battery: "#66bb6a", ev: "#f48fb1", export: "#66bb6a", import: "#ef5350" };

/** Resolve "car", "pylons.2", "turbines.0" or [x, y] to [x, y] using features. */
export function resolveRef(ref, features = {}) {
  if (Array.isArray(ref)) return ref;
  if (typeof ref !== "string") return null;
  const [name, idx] = ref.split(".");
  let v = features[name];
  if (v === undefined) return null;
  if (Array.isArray(v) && Array.isArray(v[0]) || (Array.isArray(v) && typeof v[0] === "object")) v = v[+(idx || 0)];
  if (v && v.hub) v = v.hub;
  return Array.isArray(v) && typeof v[0] === "number" ? v : null;
}

const dist = (a, b) => Math.hypot(a[0] - b[0], (a[1] - b[1]) * 0.56);
const nearest = (p, list) => (list || []).reduce((best, q) => (!best || dist(p, q) < dist(p, best) ? q : best), null);

/** Greedy box placer: try spots around an anchor, avoid overlaps and the reserved areas. */
class Placer {
  constructor(reserved = []) { this.rects = [...reserved]; }
  free(r) {
    if (r[0] < 0.8 || r[1] < 1.5 || r[2] > 99.2 || r[3] > 98.5) return false;
    return !this.rects.some((q) => r[0] < q[2] + 0.6 && r[2] + 0.6 > q[0] && r[1] < q[3] + 0.8 && r[3] + 0.8 > q[1]);
  }
  place(anchor, w = 11, h = 10.5) {
    const [ax, ay] = anchor;
    const tries = [[-w / 2, -h - 7], [-w * 0.2, -h - 9], [-w * 0.8, -h - 9], [3, -h / 2], [-w - 3, -h / 2],
      [-w / 2, 6], [3, 4], [-w - 3, 4], [-w / 2, -h - 16], [5, -h - 12], [-w - 5, -h - 12], [-w / 2, 14]];
    for (const [dx, dy] of tries) {
      const r = [ax + dx, ay + dy, ax + dx + w, ay + dy + h];
      if (this.free(r)) { this.rects.push(r); return [+r[0].toFixed(1), +r[1].toFixed(1)]; }
    }
    const x = Math.min(Math.max(ax - w / 2, 1), 99 - w), y = Math.min(Math.max(ay - h - 7, 2), 97 - h);
    this.rects.push([x, y, x + w, y + h]);
    return [+x.toFixed(1), +y.toFixed(1)];
  }
}

/** Build {nodes, flows} from the manifest. `has(entity)` tells which entities exist. */
export function autoLayout(m, lang = "en", has = () => true) {
  const T = NAMES[lang?.startsWith("sv") ? "sv" : "en"];
  const f = m.features || {};
  const e = m.entities || {};
  const g = m.grid || {};
  const nodes = [], flows = [];
  // keep the top-right corner (price / weather) and bottom-right (panels) free
  const panelsH = g.production ? 25 : 0;
  const placer = new Placer([[74, 0, 100, 13], ...(panelsH ? [[52, 100 - panelsH, 100, 100]] : [])]);
  const house = f.grid_entry || f.house;
  const pyl = f.pylons || [];

  // ---- cross-border chips first, so plant boxes are placed around them ----
  const border = (cc) => g[`exchange_${cc.toLowerCase()}`];
  const left = f.edge_left || [0, 30], rightE = f.edge_right || [100, 30];
  const east = ["FI", "DK", "DE", "PL", "LT"].filter((c) => border(c) && has(border(c)));
  const CH = 5.2;
  if (border("NO") && has(border("NO"))) {
    const y = Math.min(Math.max(left[1] - 3, 14), 80);
    placer.rects.push([0, y - 1, 13, y + CH]);
    nodes.push({ id: "b_no", style: "border", country: "NO", title: T.NO, entity: border("NO"), x: 0.8, y, anchor: [1.2, y + 2.3], leader: false });
    const hub = nearest(left, pyl);
    flows.push({ entity: border("NO"), style: "powerline", width: 2, max: 3e9, dots: 3,
      path: [...(hub ? [hub] : []), left, [1.2, y + 2.3]], colors: { positive: COLORS.export, negative: COLORS.import } });
  }
  if (east.length) {
    const top = Math.min(Math.max(rightE[1] - (east.length * CH) / 2, 15), 98 - panelsH - east.length * CH);
    placer.rects.push([84, top - 1, 100, top + east.length * CH]);
    const hub = nearest(rightE, pyl);
    east.forEach((cc, i) => {
      const y = top + i * CH;
      const anchor = [99.2 - 13.2, y + 2.3];
      nodes.push({ id: `b_${cc}`, style: "border", country: cc, title: T[cc], entity: border(cc), right: 0.8, y, anchor, leader: false, anchor_dot: false });
      flows.push({ entity: border(cc), style: "powerline", width: 1.6, max: 3e9, dots: 2,
        path: [...(hub ? [hub] : []), [Math.min(rightE[0], 97) - 6, rightE[1]], anchor], colors: { positive: COLORS.export, negative: COLORS.import } });
    });
  }

  // ---- national production around the plants ----
  const nat = [["wind", f.wind_farm || resolveRef("turbines.0", f)], ["hydro", f.hydro], ["nuclear", f.nuclear], ["other", f.heat_plant]];
  const sources = ["hydro", "wind", "nuclear", "other"].map((k) => g[k]).filter(Boolean);
  for (const [k, anchor] of nat) {
    if (!g[k] || !anchor || !has(g[k])) continue;
    const [x, y] = placer.place(anchor, 10.5, 9.5);
    nodes.push({ id: `se_${k}`, title: T[k], entity: g[k], power_unit: "GW", share_of: sources, subtitle: T.share,
      color: COLORS[k], x, y, anchor });
    const hub = nearest(anchor, pyl);
    if (hub) flows.push({ entity: g[k], color: COLORS[k], max: 1.2e10, from: `se_${k}`, path: [hub] });
  }

  // ---- the house ----
  if (e.solar_power && f.roof_solar) {
    const [x, y] = placer.place(f.roof_solar, 9.5, 9);
    nodes.push({ id: "roof", title: T.solar, entity: e.solar_power, color: COLORS.solar, x, y, anchor: f.roof_solar });
    if (house) flows.push({ entity: e.solar_power, color: COLORS.solar, max: 10000, from: "roof", path: [house] });
  }
  if (e.grid_power && house) {
    const hub = f.house_feed || nearest(house, pyl);
    flows.push({ entity: e.grid_power, color: COLORS.grid, max: 11000, path: hub ? [hub, house] : [[house[0] + 15, house[1] - 10], house],
      colors: { positive: COLORS.import, negative: COLORS.export } });
  }
  if (e.ev_power && f.car) {
    const [x, y] = placer.place(f.car, 9, 9);
    nodes.push({ id: "car", title: T.car, entity: e.ev_power, color: COLORS.ev, x, y, anchor: f.car });
    if (house) flows.push({ entity: e.ev_power, color: COLORS.ev, max: 11000, path: [house, ...(f.charger ? [f.charger] : []), f.car] });
  }
  if ((e.battery_power || e.battery_soc) && (f.battery || f.house)) {
    const anchor = f.battery || [f.house[0] + 4, f.house[1] + 6];
    const [x, y] = placer.place(anchor, 9, 9);
    nodes.push({ id: "battery", title: T.battery, entity: e.battery_power || e.battery_soc, color: COLORS.battery, x, y, anchor,
      ...(e.battery_power && e.battery_soc ? { sub_entity: e.battery_soc, sub_decimals: 0 } : {}) });
    if (e.battery_power && house) flows.push({ entity: e.battery_power, color: COLORS.battery, max: 5000, path: [house, anchor] });
  }
  const rows = [
    e.solar_power && { icon: "mdi:white-balance-sunny", color: COLORS.solar, name: T.solar, entity: e.solar_power },
    e.grid_power && { icon: "mdi:transmission-tower", color: "#64b5f6", name: T.buys, entity: e.grid_power, value_color: COLORS.import, negative_color: COLORS.export },
    e.house_power && { icon: "mdi:home-lightning-bolt", color: "#ffe082", name: T.home, entity: e.house_power },
    e.battery_soc && { icon: "mdi:battery-high", color: COLORS.battery, name: T.battery, entity: e.battery_soc, decimals: 0 },
    e.ev_power && { icon: "mdi:car-electric", color: COLORS.ev, name: T.charging, entity: e.ev_power },
  ].filter(Boolean);
  if (rows.length && f.house) {
    const [x, y] = placer.place([f.house[0] - 14, f.house[1] + 14], 10, 4 + rows.length * 2.6);
    nodes.push({ id: "home", title: T.home, color: COLORS.solar, x, y, rows });
  }

  // ---- top-right chips ----
  if (e.spot_price) nodes.push({ id: "price", style: "panel", dock: "top-right", title: T.price, entity: e.spot_price, decimals: 2, color: COLORS.solar });
  if (e.outdoor_temperature) {
    const w = e.outdoor_temperature.startsWith("weather.");
    nodes.push({ id: "weather", style: "panel", dock: "top-right", title: T.weather, entity: e.outdoor_temperature,
      attribute: w ? "temperature" : undefined, unit: w ? "°C" : undefined, decimals: 1, color: "#90caf9",
      ...(e.wind_speed ? { sub_entity: e.wind_speed, sub_decimals: 1 } : {}) });
  }

  // ---- bottom-right panels ----
  if (g.production) {
    nodes.push({ id: "mix", style: "pie", dock: "bottom-right", title: T.mix, segments: [
      { name: T.hydro, entity: g.hydro, color: COLORS.hydro }, { name: T.wind, entity: g.wind, color: COLORS.wind },
      { name: T.nuclear, entity: g.nuclear, color: COLORS.nuclear }, { name: T.other, entity: g.other, color: COLORS.other },
    ].filter((s) => s.entity) });
    nodes.push({ id: "system", style: "stats", dock: "bottom-right", title: T.system, items: [
      { entity: g.production, label: T.production, power_unit: "GW", decimals: 1 },
      { entity: g.consumption, label: T.consumption, power_unit: "GW", decimals: 1 },
      { entity: g.net_export, label: T.net_export, power_unit: "GW", decimals: 2, color: COLORS.export, negative_color: COLORS.import },
    ].filter((s) => s.entity), footer: [
      g.fossil_free_share && { icon: "mdi:leaf", color: "#9ccc65", entity: g.fossil_free_share, suffix: T.fossil_free, decimals: 0 },
      g.wind_share && { icon: "mdi:wind-turbine", color: COLORS.wind, entity: g.wind_share, suffix: T.wind_share, decimals: 0 },
      g.export && { icon: "mdi:arrow-up-bold", color: COLORS.export, entity: g.export, suffix: " " + T.export, power_unit: "GW", decimals: 1 },
      g.import && { icon: "mdi:arrow-down-bold", color: COLORS.import, entity: g.import, suffix: " " + T.import, power_unit: "GW", decimals: 1 },
      // Statnett publishes production per 15 min with a lag: show when the numbers are from
      g.production && { icon: "mdi:clock-outline", color: "#b0bec5", entity: g.production, attribute: "measured_at", time: true },
    ].filter(Boolean) });
  }
  return { nodes, flows };
}
