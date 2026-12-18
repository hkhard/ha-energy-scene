"""Parsers for Statnett's Nordic driftsdata feed (the data behind Svenska kraftnät's
"Kontrollrummet"). Pure Python so it can be unit tested without Home Assistant."""
from __future__ import annotations

BASE = "https://driftsdata.statnett.no/restapi"
OVERVIEW = f"{BASE}/ProductionConsumption/GetLatestDetailedOverview"
FLOW = f"{BASE}/PhysicalFlowMap/GetFlow"

# Neighbours Sweden has interconnectors with (Elspot area prefix -> country code)
NEIGHBOURS = ("NO", "FI", "DK", "DE", "PL", "LT")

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
    for row, key in ROWS.items():
        cells = data.get(row) or []
        out[key] = _num(cells[col].get("value")) if col < len(cells) else None
    out["measured_at"] = data.get("MeasuredAt")
    return out


def parse_flows(rows: list[dict]) -> dict:
    """Net export (MW, + = out of Sweden) per neighbouring country and per link.

    A row means `Value` MW flows from OutArea to InArea (negative = the other way).
    """
    per_country = {c: 0.0 for c in NEIGHBOURS}
    links = {}
    for r in rows:
        a, b, v = r.get("OutAreaElspotId", ""), r.get("InAreaElspotId", ""), r.get("Value") or 0.0
        if a.startswith("SE") and not b.startswith("SE"):
            exp, other = v, b
        elif b.startswith("SE") and not a.startswith("SE"):
            exp, other = -v, a
        else:
            continue
        country = other[:2]
        per_country[country] = per_country.get(country, 0.0) + exp
        se = a if a.startswith("SE") else b
        links[f"{se}-{other}"] = round(exp, 1)
    export = sum(v for v in links.values() if v > 0)
    imp = -sum(v for v in links.values() if v < 0)
    return {
        "countries": {k: round(v, 1) for k, v in per_country.items()},
        "links": links,
        "export": round(export, 1),
        "import": round(imp, 1),
        "net_export": round(export - imp, 1),
    }


def summarise(overview: dict, flows: dict) -> dict:
    """Merge both feeds and add derived shares."""
    out = {**overview, **flows}
    prod = overview.get("production") or 0
    clean = sum(overview.get(k) or 0 for k in ("nuclear", "hydro", "wind"))
    out["wind_share"] = round(100 * (overview.get("wind") or 0) / prod, 1) if prod else None
    # lower bound: "not specified" (CHP, solar, ...) is counted as not fossil free
    out["fossil_free_share"] = round(100 * min(1, clean / prod), 1) if prod else None
    return out
