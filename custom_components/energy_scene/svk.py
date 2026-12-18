"""Parsers for Statnett's Nordic driftsdata feed (the data behind Svenska kraftnät's
"Kontrollrummet"). Pure Python so it can be unit tested without Home Assistant."""
from __future__ import annotations

from datetime import datetime, timezone

from .countries import ALIASES, NEIGHBOURS as ALL_NEIGHBOURS

BASE = "https://driftsdata.statnett.no/restapi"
OVERVIEW = f"{BASE}/ProductionConsumption/GetLatestDetailedOverview"
FLOW = f"{BASE}/PhysicalFlowMap/GetFlow"

# Countries in the overview table: SE, DK, NO, FI, EE, LT, LV
NEIGHBOURS = ALL_NEIGHBOURS["SE"]

ROWS = {
    "ProductionData": "production",
    "ConsumptionData": "consumption",
    "NuclearData": "nuclear",
    "HydroData": "hydro",
    "WindData": "wind",
    "ThermalData": "thermal",
    "NotSpecifiedData": "other",
}


def _num(text) -> float | None:
    if text is None:
        return None
    t = str(text).replace("\xa0", "").replace(" ", "").replace(",", ".")
    try:
        return float(t)
    except ValueError:
        return None


def parse_overview(data: dict, country: str = "SE") -> dict[str, float | None]:
    """Pick one country's column out of the overview table."""
    headers = [h.get("value") for h in data.get("Headers", [])]
    col = headers.index(country)
    out = {}
    stamps = []
    for row, key in ROWS.items():
        cells = data.get(row) or []
        cell = cells[col] if col < len(cells) else {}
        out[key] = _num(cell.get("value"))
        if cell.get("measuredAt"):
            stamps.append(str(cell["measuredAt"]))
    # production is published per 15 minutes with a lag; the per-cell stamp is the honest one
    out["measured_at"] = _iso(max(stamps)) if stamps else _iso(data.get("MeasuredAt"))
    return out


def _iso(value) -> str | None:
    """Epoch ms or an ISO string with 7 fraction digits -> ISO 8601 UTC (seconds)."""
    if value in (None, ""):
        return None
    try:
        if isinstance(value, (int, float)):
            t = datetime.fromtimestamp(value / 1000, timezone.utc)
        else:
            s = str(value).replace("Z", "+00:00")
            date, _, rest = s.partition("T")
            clock, sign, offset = rest.partition("+") if "+" in rest else rest.partition("-")
            t = datetime.fromisoformat(f"{date}T{clock.split('.')[0]}{sign + offset if sign else '+00:00'}")
        return t.astimezone(timezone.utc).isoformat(timespec="seconds")
    except (ValueError, OverflowError, OSError):
        return None


def _country(area: str) -> str:
    return ALIASES.get(area, ALIASES.get(area[:2], area[:2]))


def parse_flows(rows: list[dict], home: str = "SE") -> dict:
    """Net export (MW, + = out of `home`) per neighbouring country and per link.

    A row means `Value` MW flows from OutArea to InArea (negative = the other way).
    """
    per_country = {c: 0.0 for c in ALL_NEIGHBOURS.get(home, ())}
    links = {}
    stamp = max((r.get("MeasureDate") or 0 for r in rows), default=0)
    for r in rows:
        a, b, v = r.get("OutAreaElspotId", ""), r.get("InAreaElspotId", ""), r.get("Value") or 0.0
        a_home, b_home = _country(a) == home, _country(b) == home
        if a_home and not b_home:
            exp, mine, other = v, a, b
        elif b_home and not a_home:
            exp, mine, other = -v, b, a
        else:
            continue
        country = _country(other)
        per_country[country] = per_country.get(country, 0.0) + exp
        links[f"{mine}-{other}"] = round(links.get(f"{mine}-{other}", 0.0) + exp, 1)
    export = sum(v for v in links.values() if v > 0)
    imp = -sum(v for v in links.values() if v < 0)
    return {
        "countries": {k: round(v, 1) for k, v in per_country.items()},
        "links": links,
        "export": round(export, 1),
        "import": round(imp, 1),
        "net_export": round(export - imp, 1),
        "flow_measured_at": _iso(stamp) if stamp else None,
    }


def summarise(overview: dict, flows: dict) -> dict:
    """Merge production and flows and add derived shares (works for every source)."""
    out = {**overview, **flows}
    prod = overview.get("production") or 0
    if overview.get("fossil") is not None:
        fossil_free = prod - overview["fossil"]
    else:
        # lower bound: thermal and "not specified" (CHP, solar, ...) count as not fossil free
        fossil_free = sum(overview.get(k) or 0 for k in ("nuclear", "hydro", "wind", "solar"))
    out["wind_share"] = round(100 * (overview.get("wind") or 0) / prod, 1) if prod else None
    out["fossil_free_share"] = round(100 * max(0, min(1, fossil_free / prod)), 1) if prod else None
    return out
