"""Parsers for the non-Nordic grid sources. Pure Python so they can be unit tested.

Every parser returns the same shape as svk.parse_overview + svk.parse_flows:
production, consumption, hydro, wind, solar, nuclear, fossil, other (MW), measured_at,
countries {ISO: MW, + = export}, links, export, import, net_export, flow_measured_at.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from .countries import ALIASES, NEIGHBOURS
from .svk import _iso

# ---------------------------------------------------------------- Energy-Charts (Fraunhofer ISE)
ENERGY_CHARTS = "https://api.energy-charts.info"
ENERGY_CHARTS_WINDOW_H = 12  # some countries lag 5 hours behind
MAX_MW = 150_000  # more than any European country uses; larger values are data errors


def energy_charts_urls(code: str, now: datetime | None = None) -> tuple[str, str]:
    now = now or datetime.now(timezone.utc)
    fmt = "%Y-%m-%dT%H:%MZ"
    q = f"country={code}&start={(now - timedelta(hours=ENERGY_CHARTS_WINDOW_H)).strftime(fmt)}&end={now.strftime(fmt)}"
    return f"{ENERGY_CHARTS}/public_power?{q}", f"{ENERGY_CHARTS}/cbpf?{q}"


def _ec_kind(name: str) -> str | None:
    n = name.lower()
    if "consumption" in n or "cross border" in n or "residual" in n or "share" in n:
        return None  # storage charging, trade and derived series
    if n == "load":
        return "consumption"
    for prefix, kind in (("hydro", "hydro"), ("wind", "wind"), ("solar", "solar"),
                         ("nuclear", "nuclear"), ("fossil", "fossil")):
        if n.startswith(prefix):
            return kind
    return "other"  # biomass, waste, geothermal, battery, others


def parse_energy_charts_power(data: dict) -> dict:
    """Newest complete 15 min (or hourly) step of /public_power."""
    ts = data.get("unix_seconds") or []
    series = [(_ec_kind(p.get("name", "")), p.get("data") or []) for p in data.get("production_types", [])]
    gen = [(k, d) for k, d in series if k and k != "consumption"]
    load = next((d for k, d in series if k == "consumption"), None)
    at = lambda d, i: d[i] if i < len(d) else None  # noqa: E731
    chosen = None
    for i in range(len(ts) - 1, -1, -1):
        vals = [at(d, i) for _, d in gen]
        known = [v for v in vals if v is not None]
        if not gen or len(known) < 0.6 * len(gen):
            continue
        total = sum(v for v in known if v > 0)
        l = at(load, i) if load else None
        if load and l is None:
            continue
        if l and total > 3 * l:  # occasional unit glitches in the newest values
            continue
        if total > MAX_MW or (l or 0) > MAX_MW:  # glitches like Poland's 800 GW of gas
            continue
        chosen = i
        break
    out = {k: None for k in ("production", "consumption", "hydro", "wind", "solar", "nuclear", "fossil", "other")}
    out["measured_at"] = None
    if chosen is None:
        return out
    for kind, d in gen:
        v = at(d, chosen)
        if v is None:
            continue
        out[kind] = round((out[kind] or 0) + max(v, 0), 1)
    out["production"] = round(sum(out[k] or 0 for k in ("hydro", "wind", "solar", "nuclear", "fossil", "other")), 1)
    out["consumption"] = round(at(load, chosen), 1) if load and at(load, chosen) is not None else None
    out["measured_at"] = _iso(ts[chosen] * 1000)
    return out


def parse_energy_charts_flows(data: dict, home: str) -> dict:
    """/cbpf: physical flows per neighbour in GW, + = import. We use MW and + = export."""
    ts = data.get("unix_seconds") or []
    rows = [(r.get("name", ""), r.get("data") or []) for r in data.get("countries", [])]
    borders = [d for n, d in rows if n != "sum" and ALIASES.get(n)]
    cover = [sum(1 for d in borders if i < len(d) and d[i]) for i in range(len(ts))]
    # borders report at different delays and unfinished ones read exactly 0.0: take the newest
    # step that has as many real values as the hour before it
    chosen = next((i for i in range(len(ts) - 1, -1, -1)
                   if cover[i] and cover[i] >= max(cover[max(0, i - 4):i], default=0)), None)
    countries = {c: 0.0 for c in NEIGHBOURS.get(home, ())}
    if chosen is not None:
        for n, d in rows:
            code = ALIASES.get(n)
            if n == "sum" or not code or code == home or chosen >= len(d) or d[chosen] is None:
                continue
            countries[code] = round(countries.get(code, 0.0) - 1000 * d[chosen], 1)
    return _totals(countries, _iso(ts[chosen] * 1000) if chosen is not None else None)


# ---------------------------------------------------------------- RTE eCO2mix (France)
RTE_URL = ("https://odre.opendatasoft.com/api/explore/v2.1/catalog/datasets/eco2mix-national-tr/records"
           "?order_by=date_heure%20desc&limit=8&where=consommation%20is%20not%20null")
RTE_BORDERS = {"ech_comm_angleterre": "GB", "ech_comm_espagne": "ES", "ech_comm_italie": "IT",
               "ech_comm_suisse": "CH", "ech_comm_allemagne_belgique": "DEBE"}


def _f(v) -> float | None:
    try:
        return None if v in (None, "") else float(v)
    except (TypeError, ValueError):
        return None


def parse_rte(data: dict) -> dict:
    """Newest complete quarter hour. RTE uses MW and negative exchange = export."""
    rows = data.get("results") or []
    r = next((x for x in rows if _f(x.get("nucleaire")) is not None and _f(x.get("consommation")) is not None), None)
    if r is None:
        return {"production": None, "consumption": None, "measured_at": None, **_totals({}, None)}
    g = lambda k: _f(r.get(k)) or 0.0  # noqa: E731
    out = {
        "hydro": g("hydraulique"), "wind": g("eolien"), "solar": g("solaire"), "nuclear": g("nucleaire"),
        "fossil": g("gaz") + g("charbon") + g("fioul"),
        "other": g("bioenergies") + max(g("destockage_batterie"), 0.0),
        "consumption": _f(r.get("consommation")),
    }
    out["production"] = round(sum(out[k] for k in ("hydro", "wind", "solar", "nuclear", "fossil", "other")), 1)
    stamp = _iso(r.get("date_heure"))
    out["measured_at"] = stamp
    countries = {c: round(-_f(r.get(k)), 1) for k, c in RTE_BORDERS.items() if _f(r.get(k)) is not None}
    return {**out, **_totals(countries, stamp)}


def _totals(countries: dict, stamp: str | None) -> dict:
    export = sum(v for v in countries.values() if v > 0)
    imp = -sum(v for v in countries.values() if v < 0)
    return {"countries": countries, "links": {}, "export": round(export, 1), "import": round(imp, 1),
            "net_export": round(export - imp, 1), "flow_measured_at": stamp}
