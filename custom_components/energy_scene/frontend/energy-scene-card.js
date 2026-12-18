/*
 * energy-scene-card: cartoon house scene with info boxes and animated energy flows.
 * Coordinates are percentages (0-100) of the image width / height.
 */
const VERSION = "0.1.0";

const fmtPower = (w, unit) => {
  if (unit === "kW") w *= 1000;
  if (unit === "MW") w *= 1e6;
  if (unit === "GW") w *= 1e9;
  const a = Math.abs(w);
  if (a >= 1e9) return [(w / 1e9).toFixed(2), "GW"];
  if (a >= 1e6) return [(w / 1e6).toFixed(2), "MW"];
  if (a >= 1000) return [(w / 1000).toFixed(1), "kW"];
  return [Math.round(w).toString(), "W"];
};

const toWatts = (v, unit) =>
  v * ({ kW: 1e3, MW: 1e6, GW: 1e9 }[unit] || 1);

class EnergySceneCard extends HTMLElement {
  static getStubConfig() {
    return {
      image: "/local/energy_scene/scene.png",
      nodes: [{ id: "home", title: "Home", x: 20, y: 60, rows: [] }],
      flows: [],
    };
  }

  setConfig(config) {
    if (!config.image) throw new Error("image is required");
    this._config = { nodes: [], flows: [], ...config };
    this._ratio = config.aspect_ratio || 16 / 9;
    this._picked = [];
    this._flowState = {};
    this._built = false;
    if (this._hass) this._build();
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._built) this._build();
    this._update();
  }

  getCardSize() { return 8; }

  /* ---------- helpers ---------- */
  _state(entity) {
    const s = entity && this._hass?.states[entity];
    if (!s) return { value: NaN, unit: "", raw: "unavailable", s: null };
    return { value: parseFloat(s.state), unit: s.attributes.unit_of_measurement || "", raw: s.state, s };
  }

  _fmtRow(row) {
    const st = this._state(row.entity);
    if (row.attribute && st.s) return `${st.s.attributes[row.attribute] ?? "?"}${row.unit ? " " + row.unit : ""}`;
    if (isNaN(st.value)) return this._hass?.formatEntityState?.(st.s) ?? st.raw;
    if (["W", "kW", "MW", "GW"].includes(st.unit) && !row.raw) {
      const [n, u] = fmtPower(st.value, st.unit);
      return `${n} ${u}`;
    }
    const dp = row.decimals ?? (Math.abs(st.value) < 10 ? 1 : 0);
    return `${st.value.toFixed(dp)}${row.unit ?? (st.unit ? " " + st.unit : "")}`;
  }

  _vb() { return [1000, 1000 / this._ratio]; }
  _pt([x, y]) { const [w, h] = this._vb(); return [(x / 100) * w, (y / 100) * h]; }

  _pathD(points) {
    const p = points.map((q) => this._pt(q));
    if (this._config.smooth === false || p.length < 3) return "M" + p.map((q) => q.join(",")).join(" L");
    // Catmull-Rom -> cubic bezier for gentle curves along wires and roads
    let d = `M${p[0][0]},${p[0][1]}`;
    for (let i = 0; i < p.length - 1; i++) {
      const p0 = p[i - 1] || p[i], p1 = p[i], p2 = p[i + 1], p3 = p[i + 2] || p2;
      const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6];
      const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6];
      d += ` C${c1},${c2},${p2}`;
    }
    return d;
  }

  _nodeById(id) { return this._config.nodes.find((n) => n.id === id); }

  _flowPoints(f) {
    const pts = [...(f.path || [])];
    const a = f.from && this._nodeById(f.from), b = f.to && this._nodeById(f.to);
    if (a) pts.unshift([a.anchor_x ?? a.x, a.anchor_y ?? a.y]);
    if (b) pts.push([b.anchor_x ?? b.x, b.anchor_y ?? b.y]);
    return pts;
  }

  /* ---------- build DOM once ---------- */
  _build() {
    if (!this._config || !this._hass) return;
    this._built = true;
    const c = this._config;
    const [w, h] = this._vb();
    const root = this.shadowRoot || this.attachShadow({ mode: "open" });
    root.innerHTML = `
      <style>${STYLE}</style>
      <ha-card>
        <div class="scene" style="aspect-ratio:${this._ratio}">
          <img src="${c.image}" alt="">
          <svg class="flows" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none"></svg>
          <div class="nodes"></div>
          ${c.edit_mode ? `<div class="editor"><b>Edit mode</b> click to add points, drag boxes to move.
            <pre></pre><button data-a="copy">Copy</button><button data-a="clear">Clear</button></div>` : ""}
        </div>
      </ha-card>`;
    const img = root.querySelector("img");
    img.addEventListener("load", () => {
      if (!c.aspect_ratio && img.naturalWidth) {
        const r = img.naturalWidth / img.naturalHeight;
        if (Math.abs(r - this._ratio) > 0.01) { this._ratio = r; this._built = false; this._build(); this._update(); }
      }
    });

    const svg = root.querySelector("svg");
    c.flows.forEach((f, i) => {
      const pts = this._flowPoints(f);
      if (pts.length < 2) return;
      const color = f.color || "#ffca28";
      const g = document.createElementNS("http://www.w3.org/2000/svg", "g");
      g.innerHTML = `
        <path id="f${i}" d="${this._pathD(pts)}" class="wire" stroke="${color}"
              stroke-width="${f.width ?? 3}" ${f.dashed !== false ? 'stroke-dasharray="6 6"' : ""}/>
        <g class="dots"></g>`;
      svg.appendChild(g);
      this._flowState[i] = { g, key: null };
    });

    const nodesEl = root.querySelector(".nodes");
    c.nodes.forEach((n, i) => {
      const el = document.createElement("div");
      el.className = `node ${n.style || "box"}`;
      el.style.left = `${n.x}%`;
      el.style.top = `${n.y}%`;
      if (n.anchor !== false && n.style !== "panel") {
        const ax = n.anchor_x ?? n.x, ay = n.anchor_y ?? n.y;
        const dot = document.createElement("div");
        dot.className = "anchor";
        dot.style.left = `${ax}%`; dot.style.top = `${ay}%`;
        dot.style.background = n.color || "#ffca28";
        nodesEl.appendChild(dot);
      }
      el.innerHTML = `
        ${n.title ? `<div class="title"><span class="led" style="background:${n.color || "#ffca28"}"></span>${n.title}</div>` : ""}
        ${n.entity ? `<div class="big"><span class="v"></span><span class="u"></span></div>` : ""}
        ${n.subtitle ? `<div class="sub">${n.subtitle}</div>` : ""}
        ${(n.rows || []).map((r) => `<div class="row">
            ${r.icon ? `<ha-icon icon="${r.icon}" style="color:${r.color || "inherit"}"></ha-icon>` : "<span></span>"}
            <span class="name">${r.name || ""}</span><span class="val"></span></div>`).join("")}
        ${n.bar_max ? `<div class="bar"><div style="background:${n.color || "#ffca28"}"></div></div>` : ""}`;
      if (n.tap_entity || n.entity) {
        el.addEventListener("click", (ev) => {
          if (c.edit_mode) return;
          ev.stopPropagation();
          const e = new Event("hass-more-info", { bubbles: true, composed: true });
          e.detail = { entityId: n.tap_entity || n.entity };
          this.dispatchEvent(e);
        });
      }
      if (c.edit_mode) this._makeDraggable(el, n, i);
      nodesEl.appendChild(el);
      n._el = el;
    });

    if (c.edit_mode) this._setupEditor(root);
  }

  /* ---------- live updates ---------- */
  _update() {
    if (!this._built || !this._hass) return;
    const c = this._config;
    c.nodes.forEach((n) => {
      const el = n._el; if (!el) return;
      if (n.entity) {
        const st = this._state(n.entity);
        let v = st.raw, u = st.unit;
        if (!isNaN(st.value)) {
          if (["W", "kW", "MW", "GW"].includes(st.unit) && !n.raw) [v, u] = fmtPower(st.value, st.unit);
          else v = st.value.toFixed(n.decimals ?? 1);
        }
        el.querySelector(".v").textContent = v;
        el.querySelector(".u").textContent = n.unit ?? u;
        if (n.bar_max) {
          const pct = Math.max(0, Math.min(100, (Math.abs(st.value) / n.bar_max) * 100));
          el.querySelector(".bar div").style.width = `${pct || 0}%`;
        }
      }
      el.querySelectorAll(".row .val").forEach((v, i) => {
        const r = n.rows[i];
        v.textContent = this._fmtRow(r);
        const st = this._state(r.entity);
        v.style.color = r.negative_color && st.value < 0 ? r.negative_color : r.value_color || "";
      });
    });

    c.flows.forEach((f, i) => {
      const fs = this._flowState[i]; if (!fs) return;
      const st = this._state(f.entity);
      let watts = isNaN(st.value) ? 0 : toWatts(st.value, st.unit);
      if (f.invert) watts = -watts;
      const threshold = f.threshold ?? 10;
      const max = f.max ?? 5000;
      const active = Math.abs(watts) > threshold;
      // quantise so tiny fluctuations do not restart animations
      const level = active ? Math.min(1, Math.abs(watts) / max) : 0;
      const q = Math.round(level * 10);
      const key = `${active}:${watts > 0}:${q}`;
      fs.g.classList.toggle("idle", !active);
      if (key === fs.key) return;
      fs.key = key;
      const dots = fs.g.querySelector(".dots");
      dots.innerHTML = "";
      if (!active) return;
      const dur = (f.duration_max ?? 6) - ((f.duration_max ?? 6) - (f.duration_min ?? 1.2)) * (q / 10);
      const count = f.dots ?? 4;
      const r = (f.dot_size ?? 5) * (0.8 + 0.6 * (q / 10));
      const rev = watts < 0;
      for (let k = 0; k < count; k++) {
        const dot = document.createElementNS("http://www.w3.org/2000/svg", "circle");
        dot.setAttribute("r", r);
        dot.setAttribute("fill", f.dot_color || f.color || "#ffca28");
        dot.setAttribute("class", "dot");
        dot.innerHTML = `<animateMotion dur="${dur.toFixed(2)}s" repeatCount="indefinite"
          begin="-${((dur / count) * k).toFixed(2)}s" calcMode="linear"
          keyPoints="${rev ? "1;0" : "0;1"}" keyTimes="0;1"><mpath href="#f${i}"/></animateMotion>`;
        dots.appendChild(dot);
      }
    });
  }

  /* ---------- edit mode ---------- */
  _pct(ev) {
    const r = this.shadowRoot.querySelector(".scene").getBoundingClientRect();
    return [+(((ev.clientX - r.left) / r.width) * 100).toFixed(1), +(((ev.clientY - r.top) / r.height) * 100).toFixed(1)];
  }

  _setupEditor(root) {
    const scene = root.querySelector(".scene");
    const pre = root.querySelector(".editor pre");
    const svg = root.querySelector("svg");
    const preview = document.createElementNS("http://www.w3.org/2000/svg", "path");
    preview.setAttribute("class", "preview");
    svg.appendChild(preview);
    this._renderEditor = () => {
      const moved = this._config.nodes.filter((n) => n._moved)
        .map((n) => `# ${n.id || n.title}: x: ${n.x}, y: ${n.y}`).join("\n");
      pre.textContent = (this._picked.length ? `path: [${this._picked.map((p) => `[${p}]`).join(", ")}]` : "click the image to draw a flow path") + (moved ? "\n" + moved : "");
      preview.setAttribute("d", this._picked.length > 1 ? this._pathD(this._picked) : "");
    };
    scene.addEventListener("click", (ev) => {
      if (ev.target.closest(".editor") || ev.target.closest(".node")) return;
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
      const move = (e) => {
        [n.x, n.y] = this._pct(e);
        el.style.left = `${n.x}%`; el.style.top = `${n.y}%`;
        n._moved = true;
        this._renderEditor?.();
      };
      const up = () => { el.removeEventListener("pointermove", move); el.removeEventListener("pointerup", up); };
      el.addEventListener("pointermove", move);
      el.addEventListener("pointerup", up);
    });
  }
}

const STYLE = `
  ha-card { overflow: hidden; }
  .scene { position: relative; width: 100%; container-type: inline-size; user-select: none; }
  .scene > img { position: absolute; inset: 0; width: 100%; height: 100%; object-fit: cover; }
  svg.flows { position: absolute; inset: 0; width: 100%; height: 100%; pointer-events: none; overflow: visible; }
  .wire { fill: none; opacity: .55; stroke-linecap: round; transition: opacity .6s; }
  .idle .wire { opacity: .15; }
  .dot { filter: drop-shadow(0 0 4px currentColor) drop-shadow(0 0 2px #fff); }
  .preview { fill: none; stroke: #ff4081; stroke-width: 3; stroke-dasharray: 4 4; }
  .nodes { position: absolute; inset: 0; pointer-events: none; }
  .anchor { position: absolute; width: .9cqw; height: .9cqw; min-width: 7px; min-height: 7px; border-radius: 50%;
            transform: translate(-50%, -50%); border: 2px solid #fff; box-shadow: 0 0 8px rgba(255,255,255,.8); }
  .node { position: absolute; pointer-events: auto; cursor: pointer; color: #fff;
          background: rgba(40, 52, 70, .82); backdrop-filter: blur(6px); -webkit-backdrop-filter: blur(6px);
          border: 1px solid rgba(255,255,255,.12); border-radius: 10px; padding: .6cqw .9cqw;
          box-shadow: 0 4px 16px rgba(0,0,0,.35); font-size: max(10px, .75cqw); line-height: 1.35;
          min-width: 7cqw; transform: translate(-50%, -100%); }
  .node.panel { transform: none; padding: 1.2cqw 1.5cqw; border-radius: 14px; font-size: max(11px, .95cqw); }
  .node.panel .big { font-size: max(22px, 2.4cqw); }
  .title { text-transform: uppercase; letter-spacing: .04em; opacity: .9; display: flex; align-items: center; gap: .4em; font-weight: 600; }
  .led { width: .6em; height: .6em; border-radius: 50%; display: inline-block; }
  .big { font-size: max(16px, 1.6cqw); font-weight: 700; }
  .big .u { font-size: .5em; margin-left: .25em; opacity: .85; }
  .sub { opacity: .8; font-size: .9em; }
  .row { display: grid; grid-template-columns: 1.3em 1fr auto; gap: .4em; align-items: center; }
  .row ha-icon { --mdc-icon-size: 1.1em; }
  .row .val { font-weight: 700; text-align: right; }
  .bar { height: 3px; background: rgba(255,255,255,.15); border-radius: 2px; margin-top: .3em; overflow: hidden; }
  .bar div { height: 100%; transition: width 1s; }
  .editor { position: absolute; left: 8px; bottom: 8px; max-width: 60%; background: rgba(0,0,0,.8); color: #fff;
            padding: 8px; border-radius: 8px; font-size: 12px; z-index: 5; }
  .editor pre { white-space: pre-wrap; margin: 6px 0; user-select: text; }
  .editor button { margin-right: 6px; }
`;

if (!customElements.get("energy-scene-card")) {
  customElements.define("energy-scene-card", EnergySceneCard);
  window.customCards = window.customCards || [];
  window.customCards.push({
    type: "energy-scene-card",
    name: "Energy Scene",
    description: "Cartoon scene of your house with live animated energy flows",
    preview: false,
  });
  console.info(`%c ENERGY-SCENE-CARD %c ${VERSION} `, "background:#ffca28;color:#000", "background:#333;color:#fff");
}
