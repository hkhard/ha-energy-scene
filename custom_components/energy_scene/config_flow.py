"""Config flow: API keys -> house location -> entities -> generate (with progress) -> preview.

The same steps are used for reconfigure, so the scene can be redrawn at any time.
"""
from __future__ import annotations

import asyncio
import logging
from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector, EntitySelector, EntitySelectorConfig, LocationSelector, LocationSelectorConfig,
    NumberSelector, NumberSelectorConfig, NumberSelectorMode, SelectSelector, SelectSelectorConfig,
    SelectSelectorMode, TextSelector, TextSelectorConfig,
)

from . import countries, generator, scene
from .files import async_register_files
from .const import (
    CONF_ADDRESS, CONF_EXTRA_PROMPT, CONF_GOOGLE_API_KEY, CONF_HEADING, CONF_IMAGE_API_KEY,
    CONF_GRID_COUNTRY, CONF_IMAGE_MODEL, CONF_LOCATION, CONF_PROVIDER, CONF_REGENERATE, CONF_SWEDEN_GRID,
    DOMAIN, GRID_NONE,
    HOME_ENTITIES, OUTPUT_DIR, SOURCES_DIR, PROVIDER_GEMINI, PROVIDER_NONE, PROVIDER_OPENAI, URL_BASE,
)

_LOGGER = logging.getLogger(__name__)


def _opt(key, data, default=None):
    """vol.Optional that pre-fills a previous value without forcing one."""
    if data.get(key) not in (None, ""):
        return vol.Optional(key, description={"suggested_value": data[key]})
    return vol.Optional(key, default=default) if default is not None else vol.Optional(key)


def _entity_fields(data: dict) -> dict:
    fields = {}
    for k in HOME_ENTITIES:
        domain = ["sensor", "weather"] if k == "outdoor_temperature" else ["sensor"]
        fields[_opt(k, data)] = EntitySelector(EntitySelectorConfig(domain=domain))
    return fields


def _with_entities(data: dict, user_input: dict) -> dict:
    """Entry data with the home entities replaced by user_input (cleared fields are dropped)."""
    out = {k: v for k, v in data.items() if k not in HOME_ENTITIES}
    out.update({k: v for k, v in user_input.items() if k in HOME_ENTITIES and v})
    return out


class EnergySceneOptionsFlow(config_entries.OptionsFlow):
    """Configure: change the devices on the house without drawing new pictures."""

    async def async_step_init(self, user_input=None):
        entry = self.config_entry
        if user_input is not None:
            self.hass.config_entries.async_update_entry(entry, data=_with_entities(entry.data, user_input))
            self.hass.config_entries.async_schedule_reload(entry.entry_id)
            return self.async_create_entry(data={})
        return self.async_show_form(step_id="init", data_schema=vol.Schema(_entity_fields(dict(entry.data))))


class EnergySceneConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._data: dict[str, Any] = {}
        self._task: asyncio.Task | None = None
        self._candidate: dict | None = None
        self._error: str | None = None

    @property
    def _out_dir(self) -> str:
        return self.hass.config.path(OUTPUT_DIR)

    @property
    def _src_dir(self) -> str:
        return self.hass.config.path(SOURCES_DIR)

    # ---------- step 1: keys ----------
    async def async_step_user(self, user_input=None):
        if self.source == config_entries.SOURCE_USER:
            await self.async_set_unique_id(DOMAIN)
            self._abort_if_unique_id_configured()
        if user_input is not None:
            self._data.update(user_input)
            return await self.async_step_location()
        d = self._data
        schema = vol.Schema({
            vol.Required(CONF_GOOGLE_API_KEY, default=d.get(CONF_GOOGLE_API_KEY, "")): str,
            vol.Required(CONF_PROVIDER, default=d.get(CONF_PROVIDER, PROVIDER_GEMINI)): SelectSelector(
                SelectSelectorConfig(options=[PROVIDER_GEMINI, PROVIDER_OPENAI, PROVIDER_NONE],
                                     translation_key="provider")),
            _opt(CONF_IMAGE_API_KEY, d): str,
            _opt(CONF_IMAGE_MODEL, d): str,
        })
        return self.async_show_form(step_id="user", data_schema=schema)

    @staticmethod
    def async_get_options_flow(config_entry):
        return EnergySceneOptionsFlow()

    async def async_step_reconfigure(self, user_input=None):
        """Let the user change only the devices (no redraw) or go through every step."""
        self._data = dict(self._get_reconfigure_entry().data)
        return self.async_show_menu(step_id="reconfigure", menu_options=["devices", "user"])

    async def async_step_devices(self, user_input=None):
        """Change the devices on the house and keep the current pictures."""
        if user_input is not None:
            return self.async_update_reload_and_abort(
                self._get_reconfigure_entry(), data=_with_entities(self._data, user_input))
        return self.async_show_form(step_id="devices", data_schema=vol.Schema(_entity_fields(self._data)))

    # ---------- step 2: where is the house ----------
    def _default_country(self) -> str:
        d = self._data
        if d.get(CONF_GRID_COUNTRY):
            return d[CONF_GRID_COUNTRY]
        if CONF_SWEDEN_GRID in d:  # entries from before the country choice
            return "se" if d[CONF_SWEDEN_GRID] else GRID_NONE
        home = (self.hass.config.country or "").lower()
        return home if countries.provider_for(home) else GRID_NONE

    async def async_step_location(self, user_input=None):
        if user_input is not None:
            self._data.pop(CONF_SWEDEN_GRID, None)
            self._data.update(user_input)
            return await self.async_step_entities()
        d = self._data
        loc = d.get(CONF_LOCATION) or {"latitude": self.hass.config.latitude,
                                       "longitude": self.hass.config.longitude, "radius": 40}
        schema = vol.Schema({
            vol.Required(CONF_LOCATION, default=loc): LocationSelector(LocationSelectorConfig(radius=True)),
            _opt(CONF_ADDRESS, d): str,
            _opt(CONF_HEADING, d): NumberSelector(NumberSelectorConfig(min=0, max=359, mode=NumberSelectorMode.BOX)),
            _opt(CONF_EXTRA_PROMPT, d): TextSelector(TextSelectorConfig(multiline=True)),
            vol.Required(CONF_GRID_COUNTRY, default=self._default_country()): SelectSelector(SelectSelectorConfig(
                options=[GRID_NONE, *(c.lower() for c in sorted(countries.PROVIDERS, key=countries.name))], translation_key="grid_country",
                mode=SelectSelectorMode.DROPDOWN, sort=False)),
        })
        return self.async_show_form(step_id="location", data_schema=schema)

    # ---------- step 3: which sensors go on the house ----------
    async def async_step_entities(self, user_input=None):
        has_scene = await self.hass.async_add_executor_job(scene.read_manifest, self._out_dir)
        if user_input is not None:
            regenerate = user_input.pop(CONF_REGENERATE, True)
            for k in HOME_ENTITIES:
                self._data.pop(k, None)
            self._data.update(user_input)
            if self._data.get(CONF_PROVIDER) == PROVIDER_NONE or (has_scene and not regenerate):
                return await self._finish()
            return await self.async_step_generate()
        fields = _entity_fields(self._data)
        if has_scene:
            fields[vol.Required(CONF_REGENERATE, default=self.source != config_entries.SOURCE_RECONFIGURE)] = BooleanSelector()
        return self.async_show_form(step_id="entities", data_schema=vol.Schema(fields))

    # ---------- step 4: generate with progress ----------
    async def async_step_generate(self, user_input=None):
        if self._task is None:
            self._task = self.hass.async_create_task(self._generate())
        if not self._task.done():
            return self.async_show_progress(step_id="generate", progress_action="generate",
                                            progress_task=self._task)
        task, self._task = self._task, None
        try:
            self._candidate = task.result()
        except generator.SceneError as err:
            self._error = str(err)
            return self.async_show_progress_done(next_step_id="failed")
        except Exception as err:  # noqa: BLE001 - surface anything to the user
            _LOGGER.exception("Scene generation failed")
            self._error = f"{type(err).__name__}: {err}"
            return self.async_show_progress_done(next_step_id="failed")
        return self.async_show_progress_done(next_step_id="preview")

    async def _generate(self) -> dict:
        await async_register_files(self.hass)  # preview images must be served before setup ran
        d = self._data
        loc = d.get(CONF_LOCATION) or {}
        result = await scene.run_pipeline(
            async_get_clientsession(self.hass),
            provider=d[CONF_PROVIDER],
            image_key=d.get(CONF_IMAGE_API_KEY) or d[CONF_GOOGLE_API_KEY],
            model=d.get(CONF_IMAGE_MODEL) or None,
            google_key=d[CONF_GOOGLE_API_KEY],
            latitude=loc.get("latitude", self.hass.config.latitude),
            longitude=loc.get("longitude", self.hass.config.longitude),
            address=d.get(CONF_ADDRESS) or None,
            heading=d.get(CONF_HEADING),
            extra_prompt=d.get(CONF_EXTRA_PROMPT) or None,
        )
        return await self.hass.async_add_executor_job(scene.save_candidate, self._out_dir, URL_BASE, result, self._src_dir)

    # ---------- step 5: preview, accept / redraw ----------
    async def async_step_preview(self, user_input=None):
        c = self._candidate or {}
        # HA may forward the previous step's input when progress finishes instantly
        if user_input is not None and "action" in user_input:
            action = user_input["action"]
            if action == "accept":
                return await self._finish()
            await self.hass.async_add_executor_job(scene.discard_candidate, self._out_dir, c, self._src_dir)
            self._candidate = None
            if action == "redraw":
                self._data[CONF_EXTRA_PROMPT] = user_input.get(CONF_EXTRA_PROMPT, "")
                return await self.async_step_generate()
            return await self.async_step_location()
        imgs = c.get("images", {})
        feats = c.get("features", {})
        found = ", ".join(f"{k} ({len(v)})" if isinstance(v, list) else k
                          for k, v in feats.items() if v) or "-"
        schema = vol.Schema({
            vol.Required("action", default="accept"): SelectSelector(SelectSelectorConfig(
                options=["accept", "redraw", "change_location"], translation_key="preview_action",
                mode=SelectSelectorMode.LIST)),
            _opt(CONF_EXTRA_PROMPT, self._data): TextSelector(TextSelectorConfig(multiline=True)),
        })
        return self.async_show_form(step_id="preview", data_schema=schema, description_placeholders={
            "day": imgs.get("day", ""), "dusk": imgs.get("dusk", imgs.get("day", "")),
            "night": imgs.get("night", imgs.get("day", "")), "features": found,
            "warnings": "; ".join(c.get("warnings") or []) or "-",
        })

    async def async_step_failed(self, user_input=None):
        if user_input is not None and "action" in user_input:
            if user_input["action"] == "retry":
                return await self.async_step_generate()
            return await self.async_step_user()
        schema = vol.Schema({vol.Required("action", default="retry"): SelectSelector(SelectSelectorConfig(
            options=["retry", "edit_settings"], translation_key="failed_action", mode=SelectSelectorMode.LIST))})
        return self.async_show_form(step_id="failed", data_schema=schema,
                                    description_placeholders={"error": self._error or "?"})

    # ---------- done ----------
    async def _finish(self):
        if self._candidate:
            await self.hass.async_add_executor_job(scene.write_manifest, self._out_dir, self._candidate, True, self._src_dir)
        data = {k: v for k, v in self._data.items() if v not in (None, "")}
        if self.source == config_entries.SOURCE_RECONFIGURE:
            return self.async_update_reload_and_abort(self._get_reconfigure_entry(), data=data)
        return self.async_create_entry(title="Energy Scene", data=data)
