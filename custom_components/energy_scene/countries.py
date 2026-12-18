"""Countries we can show, and which public data source serves each one. Pure Python."""
from __future__ import annotations

# ISO code -> (English, Swedish). Includes neighbours that only appear as interconnectors.
NAMES: dict[str, tuple[str, str]] = {
    "AL": ("Albania", "Albanien"), "AT": ("Austria", "Österrike"), "BA": ("Bosnia", "Bosnien"),
    "BE": ("Belgium", "Belgien"), "BG": ("Bulgaria", "Bulgarien"), "CH": ("Switzerland", "Schweiz"),
    "CZ": ("Czechia", "Tjeckien"), "DE": ("Germany", "Tyskland"), "DK": ("Denmark", "Danmark"),
    "EE": ("Estonia", "Estland"), "ES": ("Spain", "Spanien"), "FI": ("Finland", "Finland"),
    "FR": ("France", "Frankrike"), "GB": ("Great Britain", "Storbritannien"), "GR": ("Greece", "Grekland"),
    "HR": ("Croatia", "Kroatien"), "HU": ("Hungary", "Ungern"), "IE": ("Ireland", "Irland"),
    "IT": ("Italy", "Italien"), "LT": ("Lithuania", "Litauen"), "LU": ("Luxembourg", "Luxemburg"),
    "LV": ("Latvia", "Lettland"), "MD": ("Moldova", "Moldavien"), "ME": ("Montenegro", "Montenegro"),
    "MK": ("North Macedonia", "Nordmakedonien"), "NL": ("Netherlands", "Nederländerna"),
    "NO": ("Norway", "Norge"), "PL": ("Poland", "Polen"), "PT": ("Portugal", "Portugal"),
    "RO": ("Romania", "Rumänien"), "RS": ("Serbia", "Serbien"), "SE": ("Sweden", "Sverige"),
    "SI": ("Slovenia", "Slovenien"), "SK": ("Slovakia", "Slovakien"), "TR": ("Turkey", "Turkiet"),
    "UA": ("Ukraine", "Ukraina"), "XK": ("Kosovo", "Kosovo"),
    "DEBE": ("Germany & Belgium", "Tyskland & Belgien"),  # RTE reports these two borders together
}

STATNETT = "statnett"
RTE = "rte"
ENERGY_CHARTS = "energy_charts"

# Home countries: Statnett's Nordic/Baltic feed is the freshest (flows every minute),
# RTE's eCO2mix serves France in near real time, Energy-Charts (Fraunhofer ISE, ENTSO-E data)
# covers the rest of Europe with a 1 to 5 hour lag.
PROVIDERS: dict[str, str] = {
    **{c: STATNETT for c in ("SE", "NO", "FI", "DK", "EE", "LV", "LT")},
    "FR": RTE,
    **{c: ENERGY_CHARTS for c in ("DE", "NL", "BE", "AT", "CH", "CZ", "PL", "IT", "ES", "PT", "IE",
                                  "GB", "SK", "HU", "SI", "HR", "RO", "BG", "GR", "LU")},
}
# Energy-Charts uses lower-case codes, and "uk" for Great Britain
ENERGY_CHARTS_CODES = {c: ("uk" if c == "GB" else c.lower()) for c, p in PROVIDERS.items() if p == ENERGY_CHARTS}

# Seconds between polls. Statnett flows change every minute; the others publish per 15 min.
POLL_SECONDS = {STATNETT: 60, RTE: 300, ENERGY_CHARTS: 600}

# Known interconnectors, so the exchange sensors exist from the start (more are added when
# the data shows them). The first one goes on the left edge of the picture.
NEIGHBOURS: dict[str, tuple[str, ...]] = {
    "SE": ("NO", "FI", "DK", "DE", "PL", "LT"),
    "NO": ("SE", "FI", "DK", "DE", "NL", "GB"),
    "FI": ("SE", "NO", "EE"),
    "DK": ("NO", "SE", "DE", "NL", "GB"),
    "EE": ("FI", "LV"),
    "LV": ("EE", "LT"),
    "LT": ("SE", "LV", "PL"),
    "FR": ("ES", "GB", "DEBE", "CH", "IT"),
    "DE": ("NL", "BE", "LU", "FR", "CH", "AT", "CZ", "PL", "DK", "SE", "NO"),
    "NL": ("GB", "BE", "DE", "DK", "NO"),
    "BE": ("GB", "FR", "LU", "NL", "DE"),
    "AT": ("DE", "CH", "IT", "SI", "HU", "CZ"),
    "CH": ("FR", "DE", "AT", "IT"),
    "CZ": ("DE", "AT", "SK", "PL"),
    "PL": ("DE", "CZ", "SK", "LT", "SE", "UA"),
    "IT": ("FR", "CH", "AT", "SI", "GR", "ME"),
    "ES": ("PT", "FR"),
    "PT": ("ES",),
    "IE": ("GB",),
    "GB": ("IE", "NO", "DK", "NL", "BE", "FR"),
}

# Energy-Charts and Statnett name -> ISO code
ALIASES = {
    "Albania": "AL", "Austria": "AT", "Belgium": "BE", "Bosnia and Herzegovina": "BA", "Bulgaria": "BG",
    "Croatia": "HR", "Czech Republic": "CZ", "Czechia": "CZ", "Denmark": "DK", "Estonia": "EE",
    "Finland": "FI", "France": "FR", "Germany": "DE", "Greece": "GR", "Hungary": "HU", "Ireland": "IE",
    "Italy": "IT", "Latvia": "LV", "Lithuania": "LT", "Luxembourg": "LU", "Moldova": "MD",
    "Montenegro": "ME", "Netherlands": "NL", "North Macedonia": "MK", "Norway": "NO", "Poland": "PL",
    "Portugal": "PT", "Romania": "RO", "Serbia": "RS", "Slovakia": "SK", "Slovenia": "SI", "Spain": "ES",
    "Sweden": "SE", "Switzerland": "CH", "Turkey": "TR", "Ukraine": "UA", "United Kingdom": "GB",
    "Kosovo": "XK",
    "EN": "GB",  # Statnett calls the North Sea Link end "EN"
}


def provider_for(country: str | None) -> str | None:
    return PROVIDERS.get((country or "").upper())


def name(country: str, language: str | None = "en") -> str:
    en, sv = NAMES.get(country, (country, country))
    return sv if (language or "").startswith("sv") else en


def system_name(country: str, language: str | None = "en") -> str:
    """Device name for the grid sensors, e.g. "Sveriges elsystem" / "Germany power system"."""
    if (language or "").startswith("sv"):
        return "Sveriges elsystem" if country == "SE" else f"Elsystemet i {name(country, 'sv')}"
    return f"{name(country)} power system"
