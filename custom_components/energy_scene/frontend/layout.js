/*
 * Automatic layout: turn scene.json (detected features + chosen entities + Sweden grid
 * sensors) into card nodes and flows, so the card works with zero YAML.
 */

const h3 = (a, b, c) => `<svg viewBox="0 0 3 2"><rect width="3" height="2" fill="${a}"/><rect y=".667" width="3" height=".667" fill="${b}"/><rect y="1.333" width="3" height=".667" fill="${c}"/></svg>`;
const v3 = (a, b, c) => `<svg viewBox="0 0 3 2"><rect width="1" height="2" fill="${a}"/><rect x="1" width="1" height="2" fill="${b}"/><rect x="2" width="1" height="2" fill="${c}"/></svg>`;
const h2 = (a, b) => `<svg viewBox="0 0 8 5"><rect width="8" height="2.5" fill="${a}"/><rect y="2.5" width="8" height="2.5" fill="${b}"/></svg>`;
const plain = (bg, extra = "") => `<svg viewBox="0 0 3 2"><rect width="3" height="2" fill="${bg}"/>${extra}</svg>`;

export const FLAGS = {
  NO: `<svg viewBox="0 0 22 16"><rect width="22" height="16" fill="#ba0c2f"/><rect x="6" width="4" height="16" fill="#fff"/><rect y="6" width="22" height="4" fill="#fff"/><rect x="7" width="2" height="16" fill="#00205b"/><rect y="7" width="22" height="2" fill="#00205b"/></svg>`,
  FI: `<svg viewBox="0 0 18 11"><rect width="18" height="11" fill="#fff"/><rect x="5" width="3" height="11" fill="#002f6c"/><rect y="4" width="18" height="3" fill="#002f6c"/></svg>`,
  DK: `<svg viewBox="0 0 37 28"><rect width="37" height="28" fill="#c8102e"/><rect x="12" width="4" height="28" fill="#fff"/><rect y="12" width="37" height="4" fill="#fff"/></svg>`,
  DE: `<svg viewBox="0 0 5 3"><rect width="5" height="1" fill="#000"/><rect y="1" width="5" height="1" fill="#dd0000"/><rect y="2" width="5" height="1" fill="#ffce00"/></svg>`,
  PL: `<svg viewBox="0 0 8 5"><rect width="8" height="2.5" fill="#fff"/><rect y="2.5" width="8" height="2.5" fill="#dc143c"/></svg>`,
  LT: `<svg viewBox="0 0 5 3"><rect width="5" height="1" fill="#fdb913"/><rect y="1" width="5" height="1" fill="#006a44"/><rect y="2" width="5" height="1" fill="#c1272d"/></svg>`,
  SE: `<svg viewBox="0 0 16 10"><rect width="16" height="10" fill="#006aa7"/><rect x="5" width="2" height="10" fill="#fecc00"/><rect y="4" width="16" height="2" fill="#fecc00"/></svg>`,
  EE: h3("#0072ce", "#000", "#fff"),
  LV: `<svg viewBox="0 0 20 10"><rect width="20" height="10" fill="#9e3039"/><rect y="4" width="20" height="2" fill="#fff"/></svg>`,
  FR: v3("#0055a4", "#fff", "#ef4135"),
  IT: v3("#009246", "#fff", "#ce2b37"),
  IE: v3("#169b62", "#fff", "#ff883e"),
  BE: v3("#000", "#fdda24", "#ef3340"),
  RO: v3("#002b7f", "#fcd116", "#ce1126"),
  MD: v3("#0046ae", "#ffd200", "#cc092f"),
  NL: h3("#ae1c28", "#fff", "#21468b"),
  LU: h3("#ed2939", "#fff", "#00a1de"),
  AT: h3("#ed2939", "#fff", "#ed2939"),
  HU: h3("#ce2939", "#fff", "#477050"),
  BG: h3("#fff", "#00966e", "#d62612"),
  HR: h3("#ff0000", "#fff", "#171796"),
  SI: h3("#fff", "#005da4", "#ed1c24"),
  SK: h3("#fff", "#0b4ea2", "#ee1c25"),
  RS: h3("#c6363c", "#0c4076", "#fff"),
  UA: h2("#0057b7", "#ffd700"),
  ES: `<svg viewBox="0 0 3 2"><rect width="3" height="2" fill="#c60b1e"/><rect y=".5" width="3" height="1" fill="#ffc400"/></svg>`,
  PT: `<svg viewBox="0 0 5 3"><rect width="5" height="3" fill="#ff0000"/><rect width="2" height="3" fill="#006600"/><circle cx="2" cy="1.5" r=".55" fill="#ffcc00"/></svg>`,
  CH: `<svg viewBox="0 0 32 32"><rect width="32" height="32" fill="#d52b1e"/><rect x="13" y="6" width="6" height="20" fill="#fff"/><rect x="6" y="13" width="20" height="6" fill="#fff"/></svg>`,
  CZ: `<svg viewBox="0 0 6 4"><rect width="6" height="2" fill="#fff"/><rect y="2" width="6" height="2" fill="#d7141a"/><path d="M0 0L3 2L0 4Z" fill="#11457e"/></svg>`,
  GR: `<svg viewBox="0 0 27 18"><rect width="27" height="18" fill="#0d5eaf"/>${[2, 6, 10, 14].map((y) => `<rect y="${y}" width="27" height="2" fill="#fff"/>`).join("")}<rect width="10" height="10" fill="#0d5eaf"/><rect x="4" width="2" height="10" fill="#fff"/><rect y="4" width="10" height="2" fill="#fff"/></svg>`,
  GB: `<svg viewBox="0 0 60 30"><rect width="60" height="30" fill="#012169"/><path d="M0 0L60 30M60 0L0 30" stroke="#fff" stroke-width="6"/><path d="M0 0L60 30M60 0L0 30" stroke="#c8102e" stroke-width="2"/><path d="M30 0V30M0 15H60" stroke="#fff" stroke-width="10"/><path d="M30 0V30M0 15H60" stroke="#c8102e" stroke-width="6"/></svg>`,
  ME: plain("#d4af37", `<rect x=".1" y=".1" width="2.8" height="1.8" fill="#c40308"/>`),
  AL: plain("#e41e20", `<circle cx="1.5" cy="1" r=".45" fill="#000"/>`),
  MK: plain("#d20000", `<circle cx="1.5" cy="1" r=".4" fill="#ffe600"/>`),
  TR: plain("#e30a17", `<circle cx="1.2" cy="1" r=".5" fill="#fff"/><circle cx="1.32" cy="1" r=".4" fill="#e30a17"/>`),
  BA: plain("#002395", `<path d="M.9 0H2.2V2Z" fill="#fecb00"/>`),
  XK: plain("#244aa5"),
};

/** Flag markup for a code. "DEBE" (France reports Germany and Belgium together) gets two flags. */
export function flagSvg(code) {
  if (FLAGS[code]) return FLAGS[code];
  if (code && code.length === 4) return (FLAGS[code.slice(0, 2)] || "") + (FLAGS[code.slice(2)] || "");
  return "";
}

// Country names: [English, Swedish]
const COUNTRY = {
  AL: ["Albania", "Albanien"], AT: ["Austria", "Österrike"], BA: ["Bosnia", "Bosnien"], BE: ["Belgium", "Belgien"],
  BG: ["Bulgaria", "Bulgarien"], CH: ["Switzerland", "Schweiz"], CZ: ["Czechia", "Tjeckien"], DE: ["Germany", "Tyskland"],
  DK: ["Denmark", "Danmark"], EE: ["Estonia", "Estland"], ES: ["Spain", "Spanien"], FI: ["Finland", "Finland"],
  FR: ["France", "Frankrike"], GB: ["Great Britain", "Storbritannien"], GR: ["Greece", "Grekland"], HR: ["Croatia", "Kroatien"],
  HU: ["Hungary", "Ungern"], IE: ["Ireland", "Irland"], IT: ["Italy", "Italien"], LT: ["Lithuania", "Litauen"],
  LU: ["Luxembourg", "Luxemburg"], LV: ["Latvia", "Lettland"], MD: ["Moldova", "Moldavien"], ME: ["Montenegro", "Montenegro"],
  MK: ["North Macedonia", "Nordmakedonien"], NL: ["Netherlands", "Nederländerna"], NO: ["Norway", "Norge"],
  PL: ["Poland", "Polen"], PT: ["Portugal", "Portugal"], RO: ["Romania", "Rumänien"], RS: ["Serbia", "Serbien"],
  SE: ["Sweden", "Sverige"], SI: ["Slovenia", "Slovenien"], SK: ["Slovakia", "Slovakien"], TR: ["Turkey", "Turkiet"],
  UA: ["Ukraine", "Ukraina"], XK: ["Kosovo", "Kosovo"], DEBE: ["Germany & Belgium", "Tyskland & Belgien"],
};
export const countryName = (code, sv) => (COUNTRY[code] || [code, code])[sv ? 1 : 0];

// Roughly the installed wind power per country (MW): national wind output / this = rotor speed
export const WIND_MAX = { SE: 17000, NO: 6000, FI: 9000, DK: 7500, EE: 700, LV: 300, LT: 1500, FR: 25000, DE: 75000,
  NL: 12000, BE: 5500, AT: 4500, CH: 100, CZ: 400, PL: 12000, IT: 13000, ES: 32000, PT: 6000, IE: 5000, GB: 32000,
  SK: 50, HU: 400, SI: 50, HR: 1200, RO: 3500, BG: 800, GR: 5500, LU: 250 };

// Neighbour shown at the left edge of the picture (the rest go right). Mirrors countries.py.
const LEFT = { SE: "NO", NO: "SE", FI: "SE", DK: "NO", EE: "FI", LV: "EE", LT: "SE", FR: "ES", DE: "NL",
  NL: "GB", BE: "GB", AT: "DE", CH: "FR", CZ: "DE", PL: "DE", IT: "FR", ES: "PT", PT: "ES", IE: "GB", GB: "IE" };

const NAMES = {
  sv: { wind: "Vindkraft", hydro: "Vattenkraft", nuclear: "Kärnkraft", other: "Värme, sol & övrigt", other_plain: "Övrigt",
        solar_nat: "Solkraft", fossil: "Fossilt", thermal: "Värmekraft",
        share: "av produktionen", solar: "Solceller", home: "Hemma", car: "Bilen", battery: "Batteri",
        buys: "Köper", sells: "Säljer", charging: "Laddar", price: "Spotpris", weather: "Ute",
        mix: "Energislag just nu", system: (c) => (c === "SE" ? "Sveriges elsystem just nu" : `Elsystemet i ${countryName(c, true)} just nu`),
        production: "produktion",
        consumption: "förbrukning", export: "export", import: "import", net_export: "nettoexport",
        fossil_free: " fossilfritt", wind_share: " vind", borders: "Utlandsförbindelser" },
  en: { wind: "Wind", hydro: "Hydro", nuclear: "Nuclear", other: "CHP, solar & other", other_plain: "Other",
        solar_nat: "Solar", fossil: "Fossil", thermal: "Thermal",
        share: "of production", solar: "Solar", home: "Home", car: "Car", battery: "Battery",
        buys: "Buying", sells: "Selling", charging: "Charging", price: "Spot price", weather: "Outside",
        mix: "Energy mix now", system: (c) => `${countryName(c, false)}'s power system now`, production: "production",
        consumption: "consumption", export: "export", import: "import", net_export: "net export",
        fossil_free: " fossil free", wind_share: " wind", borders: "Interconnectors" },
};

export const COLORS = { wind: "#26c6da", hydro: "#448aff", nuclear: "#ab47bc", other: "#ff7043",
  solar_nat: "#ffb300", fossil: "#8d6e63", thermal: "#ff8a65",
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
  const home = (m.grid_country || "SE").toUpperCase();
  const sv = !!lang?.startsWith("sv");
  const border = (cc) => g[`exchange_${cc.toLowerCase()}`];
  const leftE = f.edge_left || [0, 30], rightE = f.edge_right || [100, 30];
  const all = Object.keys(g).filter((k) => k.startsWith("exchange_")).map((k) => k.slice(9).toUpperCase())
    .filter((c) => has(border(c)));
  const lefts = all.filter((c) => c === LEFT[home]);
  const rights = all.filter((c) => !lefts.includes(c));
  while (rights.length > 6 && lefts.length < 5) lefts.push(rights.shift());  // big neighbourhoods use both edges
  const CH = 5.2;
  const chips = (list, edge, side) => {
    if (!list.length) return;
    const top = Math.min(Math.max(edge[1] - (list.length * CH) / 2, 15), 98 - (side === "right" ? panelsH : 0) - list.length * CH);
    placer.rects.push(side === "right" ? [84, top - 1, 100, top + list.length * CH] : [0, top - 1, 16, top + list.length * CH]);
    const hub = nearest(edge, pyl);
    list.forEach((cc, i) => {
      const y = top + i * CH;
      const id = cc === "NO" && side === "left" ? "b_no" : `b_${cc}`;  // ids used by node_overrides
      const anchor = side === "right" ? [99.2 - 13.2, y + 2.3] : [1.2, y + 2.3];
      const edgePt = side === "right" ? [Math.min(edge[0], 97) - 6, edge[1]] : edge;
      nodes.push({ id, style: "border", country: cc, title: countryName(cc, sv), entity: border(cc), y, anchor, leader: false,
        ...(side === "right" ? { right: 0.8, anchor_dot: false } : { x: 0.8 }) });
      flows.push({ entity: border(cc), style: "powerline", width: list.length > 1 ? 1.6 : 2, max: 3e9, dots: list.length > 1 ? 2 : 3,
        path: [...(hub ? [hub] : []), edgePt, anchor], colors: { positive: COLORS.export, negative: COLORS.import } });
    });
  };
  chips(lefts, leftE, "left");
  chips(rights, rightE, "right");

  // ---- national production around the plants ----
  const fuel = g.fossil ? "fossil" : "other";  // Statnett: "other" is mostly CHP
  const nat = [["wind", f.wind_farm || resolveRef("turbines.0", f)], ["hydro", f.hydro], ["nuclear", f.nuclear],
    ["solar_nat", f.solar_farm], [fuel, f.heat_plant]];
  const gk = (k) => g[k === "solar_nat" ? "solar" : k];
  const sources = ["hydro", "wind", "nuclear", "solar", "fossil", "thermal", "other"].map((k) => g[k]).filter(Boolean);
  const pre = home.toLowerCase();
  for (const [k, anchor] of nat) {
    const ent = gk(k);
    if (!ent || !anchor || !has(ent)) continue;
    const [x, y] = placer.place(anchor, 10.5, 9.5);
    nodes.push({ id: `${pre}_${k}`, title: T[k], entity: ent, power_unit: "GW", share_of: sources, subtitle: T.share,
      color: COLORS[k], x, y, anchor });
    const hub = nearest(anchor, pyl);
    if (hub) flows.push({ entity: ent, color: COLORS[k], max: 1.2e10, from: `${pre}_${k}`, path: [hub] });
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
      { name: T.nuclear, entity: g.nuclear, color: COLORS.nuclear }, { name: T.solar_nat, entity: g.solar, color: COLORS.solar_nat },
      { name: T.fossil, entity: g.fossil, color: COLORS.fossil }, { name: T.thermal, entity: g.thermal, color: COLORS.thermal },
      // Statnett's "not specified" holds CHP and solar; elsewhere solar has its own row
      { name: g.solar ? T.other_plain : T.other, entity: g.other, color: COLORS.other },
    ].filter((s) => s.entity && has(s.entity)) });
    nodes.push({ id: "system", style: "stats", dock: "bottom-right", title: T.system(home), items: [
      { entity: g.production, label: T.production, power_unit: "GW", decimals: 1 },
      { entity: g.consumption, label: T.consumption, power_unit: "GW", decimals: 1 },
      { entity: g.net_export, label: T.net_export, power_unit: "GW", decimals: 2, color: COLORS.export, negative_color: COLORS.import },
    ].filter((s) => s.entity), footer: [
      g.fossil_free_share && { icon: "mdi:leaf", color: "#9ccc65", entity: g.fossil_free_share, suffix: T.fossil_free, decimals: 0 },
      g.wind_share && { icon: "mdi:wind-turbine", color: COLORS.wind, entity: g.wind_share, suffix: T.wind_share, decimals: 0 },
      g.export && { icon: "mdi:arrow-up-bold", color: COLORS.export, entity: g.export, suffix: " " + T.export, power_unit: "GW", decimals: 1 },
      g.import && { icon: "mdi:arrow-down-bold", color: COLORS.import, entity: g.import, suffix: " " + T.import, power_unit: "GW", decimals: 1 },
      // production is published per 15 min (or hourly) with a lag: show when the numbers are from
      g.production && { icon: "mdi:clock-outline", color: "#b0bec5", entity: g.production, attribute: "measured_at", time: true },
    ].filter(Boolean) });
  }
  return { nodes, flows };
}
