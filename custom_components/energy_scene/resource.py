"""Register the card as a Lovelace dashboard resource, so it loads without manual steps."""
from __future__ import annotations

import logging

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.core import HomeAssistant

from .const import CARD_FILE, STATIC_URL

_LOGGER = logging.getLogger(__name__)
CARD_PATH = f"{STATIC_URL}/{CARD_FILE}"


def _lovelace_resources(hass: HomeAssistant):
    data = hass.data.get("lovelace")
    if data is None:
        return None, None
    if isinstance(data, dict):  # HA before 2025.2
        return data.get("resources"), data.get("mode", "storage")
    return getattr(data, "resources", None), getattr(data, "resource_mode", "storage")


async def async_register_card(hass: HomeAssistant, version: str) -> None:
    """Add (or update the version of) our resource in storage mode, else fall back to extra_js_url."""
    url = f"{CARD_PATH}?v={version}"
    resources, mode = _lovelace_resources(hass)
    if resources is None or mode != "storage" or not hasattr(resources, "async_create_item"):
        # YAML-mode dashboards: resources cannot be edited, inject the script on page load instead
        add_extra_js_url(hass, url)
        return
    try:
        if not resources.loaded:
            await resources.async_load()
            resources.loaded = True
        ours = [r for r in resources.async_items() if str(r.get("url", "")).split("?")[0] == CARD_PATH]
        if not ours:
            await resources.async_create_item({"res_type": "module", "url": url})
            _LOGGER.info("Added Lovelace resource %s", url)
            return
        first, *dupes = ours
        if first.get("url") != url or first.get("type") != "module":
            await resources.async_update_item(first["id"], {"res_type": "module", "url": url})
        for dupe in dupes:
            await resources.async_delete_item(dupe["id"])
    except Exception:  # noqa: BLE001 - never block setup on this
        _LOGGER.exception("Could not register Lovelace resource, falling back to extra_js_url")
        add_extra_js_url(hass, url)
