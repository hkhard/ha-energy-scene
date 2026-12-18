"""Sweden power system data from Statnett's Nordic driftsdata feed.

This is the same feed Svenska kraftnät's "Kontrollrummet" map is built on
(production per type, consumption and physical flows on every interconnector).
"""
from __future__ import annotations

import logging
from datetime import timedelta

import aiohttp
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .svk import FLOW, NEIGHBOURS, OVERVIEW, parse_flows, parse_overview, summarise  # noqa: F401

_LOGGER = logging.getLogger(__name__)


class SwedenGridCoordinator(DataUpdateCoordinator[dict]):
    def __init__(self, hass: HomeAssistant) -> None:
        super().__init__(hass, _LOGGER, name="Sweden power system",
                         update_interval=timedelta(minutes=2))
        self._session = async_get_clientsession(hass)

    async def _async_update_data(self) -> dict:
        try:
            async with self._session.get(OVERVIEW, timeout=aiohttp.ClientTimeout(total=20)) as r:
                r.raise_for_status()
                overview = parse_overview(await r.json(content_type=None))
            async with self._session.get(FLOW, timeout=aiohttp.ClientTimeout(total=20)) as r:
                r.raise_for_status()
                flows = parse_flows(await r.json(content_type=None))
        except (aiohttp.ClientError, TimeoutError, ValueError, KeyError) as err:
            raise UpdateFailed(f"Statnett driftsdata: {err}") from err
        return summarise(overview, flows)
