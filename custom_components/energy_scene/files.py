"""Serve the generated scene files over HTTP.

Registered on first use, because during the very first config flow the integration's
async_setup has not run yet, and the preview images must already be reachable.
"""
from __future__ import annotations

import os

from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant

from .const import DOMAIN, OUTPUT_DIR, URL_BASE

_KEY = f"{DOMAIN}_files_registered"


async def async_register_files(hass: HomeAssistant) -> None:
    if hass.data.get(_KEY):
        return
    hass.data[_KEY] = True
    out_dir = hass.config.path(OUTPUT_DIR)
    await hass.async_add_executor_job(lambda: os.makedirs(out_dir, exist_ok=True))
    await hass.http.async_register_static_paths([StaticPathConfig(URL_BASE, out_dir, False)])
