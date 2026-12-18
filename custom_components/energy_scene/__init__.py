"""Energy Scene: a cartoon of your own house with live animated energy flows."""
from __future__ import annotations

import logging
import os

import voluptuous as vol
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from . import generator
from .const import (
    CARD_FILE, CONF_GOOGLE_API_KEY, CONF_IMAGE_API_KEY, CONF_IMAGE_MODEL, CONF_PROVIDER,
    DOMAIN, OUTPUT_DIR, PROVIDER_NONE, STATIC_URL,
)

_LOGGER = logging.getLogger(__name__)
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

SERVICE_SCHEMA = vol.Schema({
    vol.Optional("latitude"): vol.Coerce(float),
    vol.Optional("longitude"): vol.Coerce(float),
    vol.Optional("address"): cv.string,
    vol.Optional("heading"): vol.Coerce(float),
    vol.Optional("extra_prompt"): cv.string,
    vol.Optional("filename", default="scene"): vol.Match(r"^[\w\-]+(\.(png|jpg|webp))?$"),
})


async def async_setup(hass: HomeAssistant, config) -> bool:
    """Serve and auto-load the Lovelace card."""
    path = os.path.join(os.path.dirname(__file__), "frontend")
    await hass.http.async_register_static_paths([StaticPathConfig(STATIC_URL, path, False)])
    version = "0.1.0"
    add_extra_js_url(hass, f"{STATIC_URL}/{CARD_FILE}?v={version}")
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    async def handle_generate(call: ServiceCall) -> ServiceResponse:
        conf = entry.data
        session = async_get_clientsession(hass)
        gkey = conf[CONF_GOOGLE_API_KEY]
        try:
            if call.data.get("address"):
                lat, lon = await generator.geocode(session, gkey, call.data["address"])
            else:
                lat = call.data.get("latitude", hass.config.latitude)
                lon = call.data.get("longitude", hass.config.longitude)
            images = await generator.fetch_house_images(
                session, gkey, lat, lon, call.data.get("heading"))
            out_dir = hass.config.path(OUTPUT_DIR)
            await hass.async_add_executor_job(_write_files, out_dir, images)
            result = {"latitude": lat, "longitude": lon,
                      "sources": [f"/local/energy_scene/{n}" for n in images]}
            if conf.get(CONF_PROVIDER, PROVIDER_NONE) == PROVIDER_NONE:
                return result
            prompt = generator.build_prompt(call.data.get("extra_prompt"), "streetview.jpg" in images)
            png = await generator.generate(
                session, conf[CONF_PROVIDER], conf.get(CONF_IMAGE_API_KEY) or gkey,
                conf.get(CONF_IMAGE_MODEL), prompt, images)
            stem = call.data["filename"].rsplit(".", 1)[0]
            fname = f"{stem}.{generator.image_ext(png)}"
            await hass.async_add_executor_job(_write_files, out_dir, {fname: png})
            result["image"] = f"/local/energy_scene/{fname}"
            return result
        except generator.SceneError as err:
            raise HomeAssistantError(str(err)) from err

    hass.services.async_register(
        DOMAIN, "generate_scene", handle_generate, schema=SERVICE_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    hass.services.async_remove(DOMAIN, "generate_scene")
    return True


def _write_files(out_dir: str, files: dict[str, bytes]) -> None:
    os.makedirs(out_dir, exist_ok=True)
    for name, data in files.items():
        with open(os.path.join(out_dir, name), "wb") as f:
            f.write(data)
