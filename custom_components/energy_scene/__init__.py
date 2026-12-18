"""Energy Scene: an illustration of your own house with live, animated energy flows."""
from __future__ import annotations

import logging
import os

import voluptuous as vol
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import EVENT_HOMEASSISTANT_STARTED, Platform
from homeassistant.core import CoreState, HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import generator, scene
from .files import async_register_files
from .resource import async_register_card
from .const import (
    CARD_FILE, CONF_GOOGLE_API_KEY, CONF_IMAGE_API_KEY, CONF_IMAGE_MODEL, CONF_LOCATION,
    CONF_GRID_COUNTRY, CONF_PROVIDER, CONF_SWEDEN_GRID, DOMAIN, GRID_NONE, HOME_ENTITIES, OUTPUT_DIR, PROVIDER_NONE, SOURCES_DIR, STATIC_URL,
    URL_BASE,
)
from . import countries
from .grid import GridCoordinator
from .sensor import unique_prefix

_LOGGER = logging.getLogger(__name__)
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)
PLATFORMS = [Platform.SENSOR]
VERSION = "0.5.1"

SERVICE_SCHEMA = vol.Schema({
    vol.Optional("latitude"): vol.Coerce(float),
    vol.Optional("longitude"): vol.Coerce(float),
    vol.Optional("address"): cv.string,
    vol.Optional("heading"): vol.Coerce(float),
    vol.Optional("extra_prompt"): cv.string,
})


async def async_setup(hass: HomeAssistant, config) -> bool:
    """Serve and auto-load the Lovelace card."""
    path = os.path.join(os.path.dirname(__file__), "frontend")
    await hass.http.async_register_static_paths([StaticPathConfig(STATIC_URL, path, False)])
    await async_register_files(hass)
    if hass.state is CoreState.running:
        await async_register_card(hass, VERSION)
    else:  # lovelace resources are loaded lazily, wait until HA is up
        async def _on_started(_event) -> None:
            await async_register_card(hass, VERSION)
        hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STARTED, _on_started)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    store = hass.data.setdefault(DOMAIN, {}).setdefault(entry.entry_id, {})
    country = grid_country(entry)
    _remove_other_country_entities(hass, entry, country)
    if country:
        coordinator = GridCoordinator(hass, country)
        await coordinator.async_refresh()  # a slow grid source must not block the scene
        store["grid"] = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await _sync_manifest(hass, entry)

    async def handle_generate(call: ServiceCall) -> ServiceResponse:
        """Redraw the scene from an automation / developer tools and activate it directly."""
        d = entry.data
        if d.get(CONF_PROVIDER, PROVIDER_NONE) == PROVIDER_NONE:
            raise HomeAssistantError("No image generator configured")
        loc = d.get(CONF_LOCATION) or {}
        try:
            result = await scene.run_pipeline(
                async_get_clientsession(hass), provider=d[CONF_PROVIDER],
                image_key=d.get(CONF_IMAGE_API_KEY) or d[CONF_GOOGLE_API_KEY],
                model=d.get(CONF_IMAGE_MODEL) or None, google_key=d[CONF_GOOGLE_API_KEY],
                latitude=call.data.get("latitude", loc.get("latitude", hass.config.latitude)),
                longitude=call.data.get("longitude", loc.get("longitude", hass.config.longitude)),
                address=call.data.get("address", d.get("address")),
                heading=call.data.get("heading", d.get("heading")),
                extra_prompt=call.data.get("extra_prompt", d.get("extra_prompt")),
            )
        except generator.SceneError as err:
            raise HomeAssistantError(str(err)) from err
        out_dir = hass.config.path(OUTPUT_DIR)
        src_dir = hass.config.path(SOURCES_DIR)
        manifest = await hass.async_add_executor_job(scene.save_candidate, out_dir, URL_BASE, result, src_dir)
        await hass.async_add_executor_job(scene.write_manifest, out_dir, manifest, True, src_dir)
        await _sync_manifest(hass, entry)
        return {"images": manifest["images"], "features": list(manifest["features"]),
                "warnings": manifest["warnings"]}

    hass.services.async_register(DOMAIN, "generate_scene", handle_generate, schema=SERVICE_SCHEMA,
                                 supports_response=SupportsResponse.OPTIONAL)
    return True


def grid_country(entry: ConfigEntry) -> str | None:
    """The country whose power system is shown, or None. Old entries had a Sweden on/off switch."""
    cc = entry.data.get(CONF_GRID_COUNTRY)
    if cc is None:
        cc = "SE" if entry.data.get(CONF_SWEDEN_GRID, True) else GRID_NONE
    return cc.upper() if countries.provider_for(cc) else None


def _remove_other_country_entities(hass: HomeAssistant, entry: ConfigEntry, country: str | None) -> None:
    """After switching country, drop the old country's sensors instead of leaving them unavailable."""
    reg = er.async_get(hass)
    keep = unique_prefix(entry, country) if country else None
    for ent in er.async_entries_for_config_entry(reg, entry.entry_id):
        if keep is None or not ent.unique_id.startswith(keep):
            reg.async_remove(ent.entity_id)


async def _sync_manifest(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Put the chosen home entities and our grid sensor ids into scene.json for the card."""
    out_dir = hass.config.path(OUTPUT_DIR)
    manifest = await hass.async_add_executor_job(scene.read_manifest, out_dir)
    if manifest is None:
        return
    reg = er.async_get(hass)
    grid = {}
    country = grid_country(entry)
    prefix = unique_prefix(entry, country) if country else None
    for ent in er.async_entries_for_config_entry(reg, entry.entry_id):
        if prefix and ent.unique_id.startswith(prefix):
            grid[ent.unique_id[len(prefix):]] = ent.entity_id
    manifest["entities"] = {k: entry.data[k] for k in HOME_ENTITIES if entry.data.get(k)}
    manifest["grid"] = grid
    manifest["grid_country"] = country
    await hass.async_add_executor_job(scene.write_manifest, out_dir, manifest, False,
                                      hass.config.path(SOURCES_DIR))


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if ok:
        hass.data[DOMAIN].pop(entry.entry_id, None)
        hass.services.async_remove(DOMAIN, "generate_scene")
    return ok
