"""Live power system data for one country, from the best free source for that country.

- Statnett driftsdata (SE, NO, FI, DK, EE, LV, LT): the feed behind Svenska kraftnät's
  "Kontrollrummet". Flows every minute, production per 15 min.
- RTE eCO2mix (FR): production per type, consumption and exchanges per 15 min.
- Energy-Charts by Fraunhofer ISE (rest of Europe): ENTSO-E data, 15 min or hourly, 1 to 5 h lag.
"""
from __future__ import annotations

import logging
from datetime import timedelta

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from . import countries, sources
from .svk import FLOW, OVERVIEW, parse_flows, parse_overview, summarise

_LOGGER = logging.getLogger(__name__)
USER_AGENT = "HomeAssistant-EnergyScene (+https://github.com/hkhard/ha-energy-scene)"


class GridCoordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass: HomeAssistant, country: str) -> None:
        self.country = country.upper()
        self.provider = countries.provider_for(self.country)
        if self.provider is None:
            raise ValueError(f"No grid data source for {country}")
        super().__init__(hass, _LOGGER, name=f"{self.country} power system",
                         update_interval=timedelta(seconds=countries.POLL_SECONDS[self.provider]))
        self._session = async_get_clientsession(hass)

    async def _get(self, url: str):
        async with self._session.get(url, timeout=aiohttp.ClientTimeout(total=30),
                                     headers={"User-Agent": USER_AGENT}) as r:
            r.raise_for_status()
            return await r.json(content_type=None)

    async def _fetch(self) -> dict:
        if self.provider == countries.STATNETT:
            overview = parse_overview(await self._get(OVERVIEW), self.country)
            flows = parse_flows(await self._get(FLOW), self.country)
        elif self.provider == countries.RTE:
            both = sources.parse_rte(await self._get(sources.RTE_URL))
            overview, flows = both, both
        else:
            power_url, flow_url = sources.energy_charts_urls(countries.ENERGY_CHARTS_CODES[self.country])
            overview = sources.parse_energy_charts_power(await self._get(power_url))
            flows = sources.parse_energy_charts_flows(await self._get(flow_url), self.country)
        if overview.get("production") is None and not flows.get("countries"):
            raise ValueError("no data in the response")
        return summarise(overview, flows)

    async def _async_update_data(self) -> dict:
        try:
            data = await self._fetch()
        except (aiohttp.ClientError, TimeoutError, ValueError, KeyError, TypeError) as err:
            if self.data:  # keep showing the last good values (and their measured_at) on a hiccup
                _LOGGER.debug("%s %s failed, keeping last data: %s", self.provider, self.country, err)
                return self.data
            raise UpdateFailed(f"{self.provider} {self.country}: {err}") from err
        return {**data, "country": self.country, "source": self.provider}
