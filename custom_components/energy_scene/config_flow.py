"""Config flow for Energy Scene."""
from __future__ import annotations

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.helpers.selector import SelectSelector, SelectSelectorConfig

from .const import (
    CONF_GOOGLE_API_KEY, CONF_IMAGE_API_KEY, CONF_IMAGE_MODEL, CONF_PROVIDER,
    DOMAIN, PROVIDER_GEMINI, PROVIDER_NONE, PROVIDER_OPENAI,
)


class EnergySceneConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        if user_input is not None:
            return self.async_create_entry(title="Energy Scene", data=user_input)
        schema = vol.Schema({
            vol.Required(CONF_GOOGLE_API_KEY): str,
            vol.Required(CONF_PROVIDER, default=PROVIDER_GEMINI): SelectSelector(
                SelectSelectorConfig(options=[PROVIDER_GEMINI, PROVIDER_OPENAI, PROVIDER_NONE])
            ),
            vol.Optional(CONF_IMAGE_API_KEY, default=""): str,
            vol.Optional(CONF_IMAGE_MODEL, default=""): str,
        })
        return self.async_show_form(step_id="user", data_schema=schema)
