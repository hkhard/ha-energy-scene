/*
 * energy-scene-card: an illustrated scene of your house with live info boxes,
 * leader lines and animated energy flows.
 * All coordinates are percentages (0-100) of the image width / height.
 */
import { Ambient, AMBIENT_CSS, AMBIENT_DEFS } from "./ambient.js?v=0.5.1";
import { autoLayout, resolveRef, flagSvg, pickLang, COLORS, WIND_MAX } from "./layout.js?v=0.5.1";
import { LABELS } from "./i18n.js?v=0.5.1";

const VERSION = "0.5.1";
const DEFAULT_SCENE = "/energy_scene_files/scene.json";
const SVGNS = "http://www.w3.org/2000/svg";
const POWER = { W: 1, kW: 1e3, MW: 1e6, GW: 1e9 };

const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

class EnergySceneCard extends HTMLElement {
  static getStubConfig() { return {}; }

  setConfig(config) {
    this._config = JSON.parse(JSON.stringify(config || {}));
    this._ratio = config.aspect_ratio || 16 / 9;
    this._picked = [];
    this._flowState = {};
    this._built = false;
    this._manifest = null;
    this._ambient = this._ambient || new Ambient(this);
    this._sceneUrl = config.scene || (config.image || config.images ? null : DEFAULT_SCENE);
    this._sceneText = null;
    if (this._sceneUrl) this._loadScene(this._sceneUrl);
    else this._manifest = {};
    if (this._hass) { this._build(); this._update(); }
  }

  connectedCallback() {
    // HA detaches cards when switching views; pick up where we left off
    if (this._built && this._ro) {
      const scene = this.shadowRoot?.querySelector(".scene");
      if (scene) this._ro.observe(scene);
    }
    this._watchScene();
    if (this._hass) this._update();
  }

  disconnectedCallback() {
    this._ro?.disconnect();
    clearInterval(this._sceneTimer); this._sceneTimer = null;
    document.removeEventListener("visibilitychange", this._onVisible);
  }

  /** scene.json changes after Reconfigure (new sensors) or a redraw: reload it without a page refresh. */
  _watchScene() {
    if (!this._sceneUrl || this._sceneTimer) return;
    this._onVisible ||= () => { if (!document.hidden && this._sceneUrl) this._loadScene(this._sceneUrl, true); };
    this._sceneTimer = setInterval(() => { if (!document.hidden && this._sceneUrl) this._loadScene(this._sceneUrl, true); },
      (this._config?.scene_refresh ?? 60) * 1000);
    document.addEventListener("visibilitychange", this._onVisible);
  }

  async _loadScene(url, quiet = false) {
    try {
      const r = await fetch(`${url}${url.includes("?") ? "&" : "?"}t=${Date.now()}`, { cache: "no-store" });
      if (!r.ok) throw new Error(`HTTP ${r.status}`);
      const text = await r.text();
      if (quiet && text === this._sceneText) return;  // unchanged: keep the running animation
      this._sceneText = text;
      const m = JSON.parse(text);
      const base = url.slice(0, url.lastIndexOf("/") + 1);
      // image urls in scene.json may be relative to the manifest
      m.images = Object.fromEntries(Object.entries(m.images || {}).map(([k, v]) =>
        [k, /^(\/|https?:|data:)/.test(v) ? v : base + v.replace(/^\.\//, "")]));
      this._manifest = m;
    } catch (err) {
      if (quiet && this._manifest && !this._manifest.error) return;  // keep showing the last good scene
      this._manifest = { error: { url, message: err.message } };
    }
    this._built = false;
    if (this._hass) { this._build(); this._update(); }
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._built) this._build();
    this._update();
  }

  /** Images, nodes and flows after merging card config with scene.json. */
  _compose() {
    const c = this._config, m0 = this._manifest || {};
    // card config may add or override the entity mapping from scene.json
    const m = { ...m0, grid_country: c.grid_country || m0.grid_country, entities: { ...(m0.entities || {}), ...(c.entities || {}) }, grid: { ...(m0.grid || {}), ...(c.grid || {}) } };
    const f = m.features || {};
    const images = c.images || (c.image ? { day: c.image } : m.images || {});
    const has = (e) => !!this._hass?.states?.[e];
    const lang = this._hass?.locale?.language || this._hass?.language || "en";
    const auto = c.nodes || c.flows ? { nodes: [], flows: [] } : autoLayout(m, lang, has);
    const ov = c.node_overrides || {};
    const nodes = [...(c.nodes || auto.nodes), ...(c.extra_nodes || [])]
      .filter((n) => ov[n.id] !== false)
      .map((n) => {
        const o = ov[n.id];
        if (!o) return n;
        const m2 = { ...n, ...o };
        if (o.x != null && o.right == null) delete m2.right;   // a dragged box gets plain x/y
        if (o.y != null && o.bottom == null) delete m2.bottom;
        return m2;
      })
      .map((n) => ({ ...n, anchor: n.anchor ? resolveRef(n.anchor, f) : null }));
    const flows = [...(c.flows || auto.flows), ...(c.extra_flows || [])].map((fl) => ({
      ...fl, path: (fl.path || []).map((p) => resolveRef(p, f)).filter(Boolean) }));
    const amb = c.ambient === false ? null : { ...(c.ambient || {}) };
    if (amb) {
      const e = m.entities || {}, g = m.grid || {};
      amb.wind_entity ??= e.wind_speed || g.wind;
      if (amb.wind_entity === g.wind) amb.wind_max ??= WIND_MAX[(m.grid_country || "SE").toUpperCase()];
      if (amb.weather_entity === undefined) {
        amb.weather_entity = e.outdoor_temperature?.startsWith("weather.") ? e.outdoor_temperature
          : Object.keys(this._hass?.states || {}).find((k) => k.startsWith("weather."));
      }
    }
    return { images, nodes, flows, features: f, ambient: amb };
  }

  getCardSize() { return 9; }

  /* ---------------- formatting ---------------- */
  _num(v, dp) {
    const lang = this._hass?.locale?.language || this._hass?.language || navigator.language;
    return new Intl.NumberFormat(lang, { minimumFractionDigits: dp, maximumFractionDigits: dp }).format(v);
  }

  _state(entity) {
    const s = entity && this._hass?.states?.[entity];
    if (!s) return { value: NaN, unit: "", raw: "—", s: null };
    return { value: parseFloat(s.state), unit: s.attributes.unit_of_measurement || "", raw: s.state, s };
  }

  _watts(entity) {
    const st = this._state(entity);
    return isNaN(st.value) ? 0 : st.value * (POWER[st.unit] || 1);
  }

  /** returns [value, unit] for display */
  _fmt(st, o = {}) {
    if (o.attribute && st.s) {
      const a = st.s.attributes[o.attribute];
      if (o.time) {  // ISO timestamp attribute -> local clock time
        const d = a ? new Date(a) : null;
        const lang = this._hass?.locale?.language || navigator.language;
        return [d && !isNaN(d) ? d.toLocaleTimeString(lang, { hour: "2-digit", minute: "2-digit" }) : "—", ""];
      }
      return [typeof a === "number" ? this._num(a, o.decimals ?? 1) : String(a ?? "—"), o.unit ?? ""];
    }
    if (isNaN(st.value)) return [st.s && this._hass.formatEntityState ? this._hass.formatEntityState(st.s) : st.raw, ""];
    if (POWER[st.unit] && o.unit === undefined && !o.raw) {
      const w = st.value * POWER[st.unit], a = Math.abs(w);
      const [div, u] = o.power_unit ? [POWER[o.power_unit], o.power_unit]
        : a >= 1e9 ? [1e9, "GW"] : a >= 1e6 ? [1e6, "MW"] : a >= 1e3 ? [1e3, "kW"] : [1, "W"];
      const v = w / div;
      const dp = o.decimals ?? (div === 1 ? 0 : Math.abs(v) < 1 ? 2 : 1);
      return [this._num(v, dp), u];
    }
    const dp = o.decimals ?? (Math.abs(st.value) < 10 ? 1 : 0);
    return [this._num(st.value, dp), o.unit ?? st.unit];
  }

  /* ---------------- geometry ---------------- */
  _vb() { return [1000, 1000 / this._ratio]; }
  _pt([x, y]) { const [w, h] = this._vb(); return [(x / 100) * w, (y / 100) * h]; }

  _pathD(points) {
    const p = points.map((q) => this._pt(q));
    if (this._config.smooth === false || p.length < 3) return "M" + p.map((q) => q.join(",")).join(" L");
    let d = `M${p[0]}`;
    for (let i = 0; i < p.length - 1; i++) {
      const p0 = p[i - 1] || p[i], p1 = p[i], p2 = p[i + 1], p3 = p[i + 2] || p2;
      const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
      const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
      d += ` C${c1} ${c2} ${p2}`;
    }
    return d;
  }

  _node(id) { return (this._nodes || []).find((n) => n.id === id); }
  _anchor(n) { return n.anchor ? n.anchor : null; }

  _flowPoints(f) {
    const pts = [...(f.path || [])];
    const a = f.from && this._node(f.from), b = f.to && this._node(f.to);
    if (a?.anchor) pts.unshift(a.anchor);
    if (b?.anchor) pts.push(b.anchor);
    return pts;
  }

  /* ---------------- build ---------------- */
  _build() {
    if (!this._config || !this._hass || !this._manifest) return;
    this._built = true;
    const c = this._config;
    const root = this.shadowRoot || this.attachShadow({ mode: "open" });
    if (this._manifest.error) {
      const { url, message } = this._manifest.error;
      const L = LABELS[pickLang(this._hass?.locale?.language || this._hass?.language)] || LABELS.en;
      const msg = (L.load_error || LABELS.en.load_error).replace("{url}", url).replace("{error}", message);
      root.innerHTML = `<style>${STYLE}</style><ha-card><div class="err">${esc(msg)}</div></ha-card>`;
      return;
    }
    const comp = this._compose();
    this._nodes = comp.nodes;
    this._flows = comp.flows;
    const [w, h] = this._vb();
    root.innerHTML = `
      <style>${STYLE}${AMBIENT_CSS}</style>
      <ha-card class="${c.card_style === "flat" ? "flat" : ""}">
        <div class="scene" style="aspect-ratio:${this._ratio}">
          <div class="stack"></div>
          <svg class="fx amb" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none">
            <defs>${AMBIENT_DEFS}</defs><g class="ambient"></g>
          </svg>
          <div class="ambient-overlay"></div>
          <svg class="fx flows" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none">
            <defs>
              <filter id="glow" x="-50%" y="-50%" width="200%" height="200%">
                <feGaussianBlur stdDeviation="3" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge>
              </filter>
              <filter id="soft" x="-20%" y="-20%" width="140%" height="140%"><feGaussianBlur stdDeviation="2.5"/></filter>
            </defs>
            <g class="wires"></g><g class="leaders"></g><g class="dots"></g><g class="anchors"></g>
          </svg>
          <div class="nodes"></div>
          ${c.edit_mode ? `<div class="editor"><b>Edit mode</b> · click image = add path point · drag boxes · shift+drag box = move its anchor
            <pre></pre><button data-a="copy">Copy</button><button data-a="clear">Clear path</button></div>` : ""}
        </div>
      </ha-card>`;
    const img = comp.ambient
      ? this._ambient.build({ svg: root.querySelector(".ambient"), overlay: root.querySelector(".ambient-overlay"),
          stack: root.querySelector(".stack"), features: comp.features, images: comp.images, config: comp.ambient })
      : Object.assign(root.querySelector(".stack").appendChild(document.createElement("img")), { src: comp.images.day || "" });
    if (!comp.ambient) this._ambient.stack = null;
    img.addEventListener("load", () => {
      if (c.aspect_ratio || !img.naturalWidth) return;
      const r = img.naturalWidth / img.naturalHeight;
      if (Math.abs(r - this._ratio) > 0.01) { this._ratio = r; this._build(); this._update(); }
    });

    const svg = root.querySelector("svg.flows");
    const wires = svg.querySelector(".wires"), dotsL = svg.querySelector(".dots"), anchors = svg.querySelector(".anchors");
    this._flowState = {};
    this._flows.forEach((f, i) => {
      const pts = this._flowPoints(f);
      if (pts.length < 2) return;
      const color = f.color || "#ffca28";
      const sw = f.width ?? 2.2;
      const d = this._pathD(pts);
      const g = document.createElementNS(SVGNS, "g");
      g.setAttribute("class", "flow");
      g.style.setProperty("--c", color);
      g.innerHTML =
        (f.style === "powerline"
          ? `<path d="${d}" class="wire-base" stroke="#fff" stroke-width="${sw * 1.6}"/>
             <path id="f${i}" d="${d}" class="wire march" stroke="${color}" stroke-width="${sw * 1.6}" stroke-dasharray="16 22"/>`
          : `<path d="${d}" class="wire-glow" stroke="${color}" stroke-width="${sw * 4}" filter="url(#soft)"/>
             <path id="f${i}" d="${d}" class="wire march" stroke="${color}" stroke-width="${sw}"
                   ${f.dashed === false ? "" : 'stroke-dasharray="7 6"'}/>`);
      wires.appendChild(g);
      const dots = document.createElementNS(SVGNS, "g");
      dotsL.appendChild(dots);
      this._flowState[i] = { g, dots, key: null };
    });

    const nodesEl = root.querySelector(".nodes");
    const docks = {};
    const dockFor = (name) => docks[name] ||= nodesEl.appendChild(Object.assign(document.createElement("div"), { className: `dock ${name}` }));
    this._nodes.forEach((n, i) => {
      const el = document.createElement("div");
      const style = n.style || "box";
      const low = n.priority ? n.priority === "low" : style === "pie" || style === "stats";
      el.className = `node ${style}${low ? " low" : ""}`;
      el.style.left = `${n.x}%`;
      el.style.top = `${n.y}%`;
      if (n.dock) el.classList.add("docked");
      if (n.right != null) { el.style.left = "auto"; el.style.right = `${n.right}%`; }
      if (n.bottom != null) { el.style.top = "auto"; el.style.bottom = `${n.bottom}%`; }
      if (n.width) el.style.width = `${n.width}%`;
      const color = n.color || "#ffca28";
      el.style.setProperty("--c", color);
      el.innerHTML = this._nodeHtml(n, style);
      if (n.anchor && n.anchor_dot !== false) {
        const a = document.createElementNS(SVGNS, "g");
        const [ax, ay] = this._pt(n.anchor);
        a.innerHTML = `<circle cx="${ax}" cy="${ay}" r="7" fill="${color}" opacity=".35" class="pulse"/>
                       <circle cx="${ax}" cy="${ay}" r="4.2" fill="${color}" stroke="#fff" stroke-width="1.6"/>`;
        anchors.appendChild(a);
        n._anchorEl = a;
      }
      const tap = n.tap_entity || n.entity;
      if (tap) {
        el.addEventListener("click", (ev) => {
          if (c.edit_mode) return;
          ev.stopPropagation();
          const e = new Event("hass-more-info", { bubbles: true, composed: true });
          e.detail = { entityId: tap };
          this.dispatchEvent(e);
        });
      }
      if (c.edit_mode && !n.dock) this._makeDraggable(el, n);
      (n.dock ? dockFor(n.dock) : nodesEl).appendChild(el);
      n._el = el;
    });

    this._ro?.disconnect();
    this._ro = new ResizeObserver(() => this._layoutLeaders());
    this._ro.observe(root.querySelector(".scene"));
    requestAnimationFrame(() => this._layoutLeaders());
    if (c.edit_mode) this._setupEditor(root);
  }

  _nodeHtml(n, style) {
    const title = n.title ? `<div class="title"><span class="led"></span>${esc(n.title)}</div>` : "";
    if (style === "border") {
      return `<span class="flag">${flagSvg(n.country)}</span><span class="bname">${esc(n.title || n.country)}</span>
        <span class="arrow"></span><span class="v"></span><span class="u"></span>`;
    }
    if (style === "pie") {
      return `${title}<div class="pie-wrap"><svg class="pie-svg" viewBox="-50 -50 100 100"></svg>
        <div class="legend">${(n.segments || []).map((s) =>
          `<div><span class="led" style="background:${s.color}"></span><b class="pct"></b><span>${esc(s.name)}</span></div>`).join("")}</div></div>`;
    }
    if (style === "stats") {
      return `${title}<div class="stat-row">${(n.items || []).map((s) =>
        `<div class="stat"><div class="big" style="${s.color ? `color:${s.color}` : ""}"><span class="v"></span></div>
          <div class="lbl"><span class="u"></span> ${esc(s.label || "")}</div></div>`).join("")}</div>
        ${n.footer ? `<div class="footer">${n.footer.map((f) =>
          `<span>${f.icon ? `<ha-icon icon="${f.icon}" style="color:${f.color || "inherit"}"></ha-icon>` : ""}<span class="fv"></span></span>`).join("")}</div>` : ""}`;
    }
    return `${title}
      ${n.entity ? `<div class="big"><span class="v"></span><span class="u"></span></div>` : ""}
      ${n.subtitle || n.share_of || n.sub_entity ? `<div class="sub"></div>` : ""}
      ${(n.rows || []).map((r) => `<div class="row">
          ${r.icon ? `<ha-icon icon="${r.icon}" style="color:${r.color || "inherit"}"></ha-icon>` : "<span></span>"}
          <span class="name">${esc(r.name)}</span><span class="val"></span></div>`).join("")}
      ${n.bar_max || n.share_of ? `<div class="bar"><div></div></div>` : ""}`;
  }

  /* leader lines from box edge to its anchor point */
  _layoutLeaders() {
    const root = this.shadowRoot;
    const scene = root?.querySelector(".scene");
    if (!scene) return;
    const sr = scene.getBoundingClientRect();
    if (!sr.width) return;
    const layer = root.querySelector(".leaders");
    layer.innerHTML = "";
    (this._nodes || []).forEach((n) => {
      if (!n.anchor || !n._el || n.leader === false) return;
      const r = n._el.getBoundingClientRect();
      const box = [(r.left - sr.left) / sr.width * 100, (r.top - sr.top) / sr.height * 100,
                   (r.right - sr.left) / sr.width * 100, (r.bottom - sr.top) / sr.height * 100];
      const [ax, ay] = n.anchor;
      if (ax >= box[0] && ax <= box[2] && ay >= box[1] && ay <= box[3]) return;
      const ex = Math.min(Math.max(ax, box[0] + 1), box[2] - 1), ey = Math.min(Math.max(ay, box[1]), box[3]);
      const [x1, y1] = this._pt([ex, ey]), [x2, y2] = this._pt([ax, ay]);
      const l = document.createElementNS(SVGNS, "line");
      Object.entries({ x1, y1, x2, y2, class: "leader" }).forEach(([k, v]) => l.setAttribute(k, v));
      layer.appendChild(l);
    });
  }

  /* ---------------- live update ---------------- */
  _update() {
    if (!this._built || !this._hass || !this._nodes) return;
    // one odd entity (missing attribute, text state, ...) must never freeze the rest of the card
    this._safe("ambient", () => this._ambient.update(this._hass));
    this._nodes.forEach((n, i) => this._safe(`node ${n.id ?? i}`, () => this._updateNode(n)));
    this._flows.forEach((f, i) => this._safe(`flow ${f.entity ?? i}`, () => this._updateFlow(f, i)));
  }

  _safe(what, fn) {
    try { fn(); } catch (err) {
      this._warned ||= new Set();
      if (!this._warned.has(what)) { this._warned.add(what); console.warn(`energy-scene-card: ${what}:`, err); }
    }
  }

  _updateNode(n) {
      const el = n._el; if (!el) return;
      const style = n.style || "box";
      if (style === "pie") return this._updatePie(n);
      if (style === "border") {
        const st = this._state(n.entity);
        const w = Math.abs(st.value) * (POWER[st.unit] || 1);
        const [v, u] = this._fmt({ ...st, value: Math.abs(st.value) },
          { power_unit: n.power_unit || (w >= 1e9 ? "GW" : "MW"), decimals: n.decimals ?? (w >= 1e9 ? 1 : 0) });
        el.querySelector(".v").textContent = v;
        el.querySelector(".u").textContent = u;
        const exp = st.value > 0.5, imp = st.value < -0.5;
        el.classList.toggle("exp", exp); el.classList.toggle("imp", imp);
        el.querySelector(".arrow").textContent = exp ? "→" : imp ? "←" : "·";
        el.title = exp ? "Export" : imp ? "Import" : "";
        return;
      }
      if (style === "stats") {
        el.querySelectorAll(".stat").forEach((s, i) => {
          const it = n.items[i];
          const [v, u] = this._fmt(this._state(it.entity), it);
          s.querySelector(".v").textContent = v;
          s.querySelector(".u").textContent = u;
          const neg = this._state(it.entity).value < 0;
          s.querySelector(".big").style.color = (neg && it.negative_color) || it.color || "";
        });
        el.querySelectorAll(".fv").forEach((s, i) => {
          const f = n.footer[i];
          s.textContent = f.entity ? `${f.prefix ?? ""}${this._fmt(this._state(f.entity), f).join(" ").trim()}${f.suffix ?? ""}` : f.text ?? "";
        });
        return;
      }
      const st = this._state(n.entity);
      if (n.entity) {
        const [v, u] = this._fmt(st, n);
        el.querySelector(".v").textContent = v;
        el.querySelector(".u").textContent = u;
        el.classList.toggle("neg", st.value < 0);
      }
      let pct = null;
      if (n.share_of) {
        const total = n.share_of.reduce((a, e) => a + Math.abs(this._watts(e)), 0);
        pct = total ? (Math.abs(this._watts(n.entity)) / total) * 100 : 0;
      } else if (n.bar_max) pct = Math.min(100, (Math.abs(st.value) / n.bar_max) * 100) || 0;
      const sub = el.querySelector(".sub");
      if (sub) {
        if (n.sub_entity) sub.textContent = `${n.sub_prefix ?? ""}${this._fmt(this._state(n.sub_entity), { decimals: n.sub_decimals, unit: n.sub_unit }).join(" ")}${n.subtitle ? " " + n.subtitle : ""}`;
        else if (n.share_of) sub.textContent = `${Math.round(pct)} % ${n.subtitle ?? "of production"}`;
        else sub.textContent = n.subtitle;
      }
      if (pct !== null) el.querySelector(".bar div").style.width = `${pct}%`;
      el.querySelectorAll(".row .val").forEach((v, i) => {
        const r = n.rows[i];
        const rs = this._state(r.entity);
        v.textContent = this._fmt(rs, r).join(" ").trim();
        v.style.color = (rs.value < 0 && r.negative_color) || r.value_color || "";
      });
  }

  _updatePie(n) {
    const segs = n.segments || [];
    const vals = segs.map((s) => Math.max(0, this._watts(s.entity)));
    const total = vals.reduce((a, b) => a + b, 0) || 1;
    const key = vals.map((v) => Math.round((v / total) * 200)).join();
    if (key === n._pieKey) return;
    n._pieKey = key;
    let a0 = -Math.PI / 2, html = "";
    vals.forEach((v, i) => {
      const frac = v / total;
      if (frac <= 0) return;
      const a1 = a0 + frac * Math.PI * 2;
      const big = frac > 0.5 ? 1 : 0;
      const p = (a, r) => `${(Math.cos(a) * r).toFixed(2)} ${(Math.sin(a) * r).toFixed(2)}`;
      html += frac >= 0.999
        ? `<circle r="46" fill="${segs[i].color}"/>`
        : `<path d="M0 0 L${p(a0, 46)} A46 46 0 ${big} 1 ${p(a1, 46)}Z" fill="${segs[i].color}" stroke="rgba(30,38,52,.9)" stroke-width="1.2"/>`;
      if (frac >= 0.12) {
        const m = (a0 + a1) / 2;
        html += `<text x="${(Math.cos(m) * 28).toFixed(1)}" y="${(Math.sin(m) * 28).toFixed(1)}">${Math.round(frac * 100)}%</text>`;
      }
      a0 = a1;
    });
    n._el.querySelector(".pie-svg").innerHTML = html;
    n._el.querySelectorAll(".legend .pct").forEach((p, i) => { p.textContent = `${Math.round((vals[i] / total) * 100)} %`; });
  }

  _updateFlow(f, i) {
    const fs = this._flowState[i]; if (!fs) return;
    let watts = this._watts(f.entity);
    if (f.invert) watts = -watts;
    const active = Math.abs(watts) > (f.threshold ?? 10);
    const level = active ? Math.min(1, Math.abs(watts) / (f.max ?? 5000)) : 0;
    const q = Math.round(level * 10);
    const rev = watts < 0;
    const key = `${active}:${rev}:${q}`;
    fs.g.classList.toggle("idle", !active);
    if (key === fs.key) return;
    fs.key = key;
    const dmax = f.duration_max ?? 7, dmin = f.duration_min ?? 1.4;
    const dur = dmax - (dmax - dmin) * (q / 10);
    fs.g.style.setProperty("--dur", `${(dur / 3).toFixed(2)}s`);
    fs.g.classList.toggle("rev", rev);
    if (f.colors) fs.g.querySelectorAll(".wire, .wire-glow").forEach((p) =>
      p.setAttribute("stroke", rev ? f.colors.negative : f.colors.positive));
    fs.dots.innerHTML = "";
    if (!active || f.dots === 0) return;
    const count = f.dots ?? 3;
    const r = (f.dot_size ?? 4) * (0.85 + 0.5 * (q / 10));
    const color = f.colors ? (rev ? f.colors.negative : f.colors.positive) : f.dot_color || f.color || "#ffca28";
    for (let k = 0; k < count; k++) {
      const g = document.createElementNS(SVGNS, "g");
      g.innerHTML = `
        <circle r="${r * 2.6}" fill="${color}" opacity=".28" filter="url(#soft)"/>
        <circle r="${r}" fill="${color}" filter="url(#glow)"/>
        <circle r="${r * 0.45}" fill="#fff"/>
        <animateMotion dur="${dur.toFixed(2)}s" repeatCount="indefinite" begin="-${((dur / count) * k).toFixed(2)}s"
          calcMode="linear" keyPoints="${rev ? "1;0" : "0;1"}" keyTimes="0;1"><mpath href="#f${i}"/></animateMotion>`;
      fs.dots.appendChild(g);
    }
  }

  /* ---------------- edit mode ---------------- */
  _pct(ev) {
    const r = this.shadowRoot.querySelector(".scene").getBoundingClientRect();
    return [+(((ev.clientX - r.left) / r.width) * 100).toFixed(1), +(((ev.clientY - r.top) / r.height) * 100).toFixed(1)];
  }

  _setupEditor(root) {
    const scene = root.querySelector(".scene");
    const pre = root.querySelector(".editor pre");
    const preview = document.createElementNS(SVGNS, "path");
    preview.setAttribute("class", "preview");
    root.querySelector("svg.flows").appendChild(preview);
    this._renderEditor = () => {
      const moved = this._nodes.filter((n) => n._moved && n.id)
        .map((n) => `  ${n.id}: {x: ${n.x}, y: ${n.y}${n.anchor ? `, anchor: [${n.anchor}]` : ""}}`).join("\n");
      pre.textContent = (this._picked.length ? `path: [${this._picked.map((p) => `[${p}]`).join(", ")}]` : "click the image to draw a flow path") + (moved ? "\nnode_overrides:\n" + moved : "");
      preview.setAttribute("d", this._picked.length > 1 ? this._pathD(this._picked) : "");
    };
    scene.addEventListener("click", (ev) => {
      if (ev.target.closest?.(".editor") || ev.target.closest?.(".node")) return;
      this._picked.push(this._pct(ev));
      this._renderEditor();
    });
    root.querySelector(".editor").addEventListener("click", (ev) => {
      const a = ev.target.dataset.a;
      if (a === "clear") this._picked = [];
      if (a === "copy") navigator.clipboard?.writeText(pre.textContent);
      this._renderEditor();
    });
    this._renderEditor();
  }

  _makeDraggable(el, n) {
    el.addEventListener("pointerdown", (ev) => {
      ev.preventDefault();
      el.setPointerCapture(ev.pointerId);
      if (n.right != null || n.bottom != null) {
        const sr = this.shadowRoot.querySelector(".scene").getBoundingClientRect(), r = el.getBoundingClientRect();
        n.x = +(((r.left - sr.left) / sr.width) * 100).toFixed(1); n.y = +(((r.top - sr.top) / sr.height) * 100).toFixed(1);
        delete n.right; delete n.bottom;
        Object.assign(el.style, { right: "auto", bottom: "auto", left: `${n.x}%`, top: `${n.y}%` });
      }
      const start = this._pct(ev), ox = n.x, oy = n.y, anchorMode = ev.shiftKey && n.anchor;
      const move = (e) => {
        const p = this._pct(e);
        if (anchorMode) {
          n.anchor = p;
          const [ax, ay] = this._pt(p);
          n._anchorEl.querySelectorAll("circle").forEach((c) => { c.setAttribute("cx", ax); c.setAttribute("cy", ay); });
        } else {
          n.x = +(ox + p[0] - start[0]).toFixed(1); n.y = +(oy + p[1] - start[1]).toFixed(1);
          el.style.left = `${n.x}%`; el.style.top = `${n.y}%`;
        }
        n._moved = true;
        this._layoutLeaders();
        this._renderEditor?.();
      };
      const up = () => { el.removeEventListener("pointermove", move); el.removeEventListener("pointerup", up); };
      el.addEventListener("pointermove", move);
      el.addEventListener("pointerup", up);
    });
  }
}

const STYLE = `
  :host { --box-bg: rgba(44, 54, 72, .86); --box-fg: #f4f7fb; --box-sub: rgba(225, 233, 245, .78); }
  ha-card { overflow: hidden; border-radius: var(--ha-card-border-radius, 12px); }
  ha-card.flat { background: none; border: none; box-shadow: none; border-radius: 0; }
  .scene { position: relative; width: 100%; container-type: inline-size; user-select: none;
           font-family: Inter, "SF Pro Text", Roboto, system-ui, sans-serif; }
  .err { padding: 16px; color: var(--error-color, #db4437); }
  svg.fx { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; overflow: visible; }
  .wire, .wire-base, .wire-glow { fill: none; stroke-linecap: round; stroke-linejoin: round; transition: opacity .8s; }
  .wire { opacity: .95; }
  .wire-glow { opacity: .35; }
  .wire-base { opacity: .8; }
  .march { animation: march var(--dur, 2s) linear infinite; }
  .rev .march { animation-direction: reverse; }
  @keyframes march { to { stroke-dashoffset: -26; } }
  .idle .wire { opacity: .35; animation: none; }
  .idle .wire-glow { opacity: 0; }
  .leader { stroke: rgba(255,255,255,.85); stroke-width: 1.2; stroke-dasharray: 2.5 3.5; }
  .pulse { animation: pulse 2.4s ease-out infinite; transform-box: fill-box; transform-origin: center; }
  @keyframes pulse { 0% { transform: scale(.6); opacity: .6 } 100% { transform: scale(2.2); opacity: 0 } }
  .preview { fill: none; stroke: #ff4081; stroke-width: 2.5; stroke-dasharray: 4 4; }
  .nodes { position: absolute; inset: 0; pointer-events: none; }

  .node { position: absolute; pointer-events: auto; cursor: pointer; color: var(--box-fg);
          background: var(--box-bg); backdrop-filter: blur(10px) saturate(1.2); -webkit-backdrop-filter: blur(10px) saturate(1.2);
          border: 1px solid rgba(255,255,255,.10); border-radius: .75cqw;
          padding: .65cqw .85cqw .7cqw; box-shadow: 0 .4cqw 1.6cqw rgba(10, 20, 35, .35), inset 0 1px 0 rgba(255,255,255,.06);
          font-size: max(9px, .68cqw); line-height: 1.3; min-width: 6.5cqw; box-sizing: border-box; }
  .title { text-transform: uppercase; letter-spacing: .06em; font-weight: 600; font-size: .95em;
           display: flex; align-items: center; gap: .45em; color: var(--box-sub); white-space: nowrap; }
  .led { width: .62em; height: .62em; border-radius: 50%; display: inline-block; flex: none;
         background: var(--c); box-shadow: 0 0 .5em var(--c); }
  .big { font-size: max(15px, 1.55cqw); font-weight: 700; letter-spacing: -.01em; line-height: 1.15; margin-top: .15em;
         font-variant-numeric: tabular-nums; white-space: nowrap; }
  .big .u { font-size: .48em; font-weight: 500; margin-left: .3em; color: var(--box-sub); letter-spacing: 0; }
  .sub { color: var(--box-sub); font-size: .9em; margin-top: .1em; white-space: nowrap; }
  .bar { height: .22cqw; min-height: 2px; background: rgba(255,255,255,.12); border-radius: 99px; margin-top: .45em; overflow: hidden; }
  .bar div { height: 100%; width: 0; background: var(--c); border-radius: 99px; transition: width 1.2s ease; box-shadow: 0 0 .4em var(--c); }
  .row { display: grid; grid-template-columns: 1.2em auto 1fr; gap: .25em .5em; align-items: center; margin-top: .12em; white-space: nowrap; }
  .row ha-icon { --mdc-icon-size: 1.05em; display: flex; }
  .row .val { font-weight: 700; text-align: right; padding-left: 1em; font-variant-numeric: tabular-nums; }

  .node.border { display: flex; align-items: center; gap: .45em; padding: .35cqw .6cqw; min-width: 0;
                 border-radius: 99px; font-size: max(9px, .72cqw); white-space: nowrap; }
  .node.border .flag { display: inline-flex; width: 1.6em; height: 1.1em; border-radius: 2px; overflow: hidden; box-shadow: 0 0 0 1px rgba(255,255,255,.25); }
  .node.border .flag svg { flex: 1 1 0; min-width: 0; width: 100%; height: 100%; }
  .node.border .flag:has(svg + svg) { width: 3.2em; gap: 1px; }
  .node.border .bname { color: var(--box-sub); font-weight: 600; }
  .node.border .arrow { font-weight: 800; }
  .node.border .v { font-weight: 700; font-variant-numeric: tabular-nums; }
  .node.border .u { color: var(--box-sub); font-size: .85em; }
  .node.border.exp .arrow, .node.border.exp .v { color: #81c784; }
  .node.border.imp .arrow, .node.border.imp .v { color: #ef5350; }
  .node.panel { padding: .7cqw 1cqw; }
  .dock { position: absolute; display: flex; gap: .8cqw; align-items: flex-end; pointer-events: none; }
  .dock.top-right { top: 2.5%; right: 1.5%; align-items: flex-start; }
  .dock.bottom-right { bottom: 2.5%; right: 1.5%; }
  .dock.bottom-left { bottom: 2.5%; left: 1.5%; }
  .dock.top-left { top: 2.5%; left: 1.5%; align-items: flex-start; }
  .node.docked { position: relative; left: auto !important; top: auto !important; }
  .node.panel .big { font-size: max(16px, 1.45cqw); }

  .node.pie, .node.stats { padding: 1.1cqw 1.4cqw 1.2cqw; border-radius: 1cqw; font-size: max(10px, .82cqw);
                           background: rgba(38, 48, 66, .88); }
  .node.pie .title, .node.stats .title { font-size: 1em; margin-bottom: .8em; color: #e8eef7; letter-spacing: .08em; }
  .node.pie .title .led, .node.stats .title .led { display: none; }
  .pie-wrap { display: flex; align-items: center; gap: 1.4cqw; }
  .pie-svg { width: 7.2cqw; height: 7.2cqw; flex: none; filter: drop-shadow(0 .2cqw .5cqw rgba(0,0,0,.3)); }
  .pie-svg text { fill: #fff; font-size: 11px; font-weight: 700; text-anchor: middle; dominant-baseline: central; }
  .legend { display: grid; gap: .45em; font-size: 1.05em; }
  .legend > div { display: flex; align-items: center; gap: .5em; white-space: nowrap; }
  .legend .pct { min-width: 2.8em; font-variant-numeric: tabular-nums; }
  .stat-row { display: flex; gap: 1.8cqw; }
  .stat .big { font-size: max(20px, 2.2cqw); font-weight: 600; }
  .stat .lbl { color: var(--box-sub); font-size: 1em; white-space: nowrap; }
  .footer { margin-top: 1em; display: flex; gap: 1.2em; color: #e8eef7; font-size: 1em; flex-wrap: wrap; }
  .footer > span { display: inline-flex; align-items: center; gap: .35em; }
  .footer ha-icon { --mdc-icon-size: 1.15em; display: flex; }

  @container (max-width: 900px) {
    .node.low { display: none; }
    .node { font-size: max(7px, .9cqw); padding: .8cqw 1cqw; }
    .big { font-size: max(11px, 2cqw); }
    .sub, .bar { display: none; }
  }
  .editor { position: absolute; left: 8px; bottom: 8px; max-width: 60%; background: rgba(0,0,0,.82); color: #fff;
            padding: 8px 10px; border-radius: 8px; font: 12px/1.4 ui-monospace, monospace; z-index: 5; }
  .editor pre { white-space: pre-wrap; margin: 6px 0; user-select: text; }
  .editor button { margin-right: 6px; }
`;

if (!customElements.get("energy-scene-card")) {
  customElements.define("energy-scene-card", EnergySceneCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "energy-scene-card",
    name: "Energy Scene",
    description: "Illustrated scene of your house with live animated energy flows",
    preview: false,
  });
  console.info(`%c ENERGY-SCENE-CARD %c ${VERSION} `, "background:#ffca28;color:#000;font-weight:700", "background:#333;color:#fff");
}
