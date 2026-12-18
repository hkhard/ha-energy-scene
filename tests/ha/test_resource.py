"""The card registers itself as a Lovelace resource (storage mode) without duplicates."""
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

from homeassistant.components.lovelace.resources import ResourceStorageCollection
from homeassistant.exceptions import HomeAssistantError

from custom_components.energy_scene.resource import async_register_card


async def _setup(hass, items=()):
    res = ResourceStorageCollection(hass, MagicMock(async_load=AsyncMock(side_effect=HomeAssistantError)))
    await res.async_load()
    res.loaded = True
    for item in items:
        await res.async_create_item(item)
    hass.data["lovelace"] = SimpleNamespace(resource_mode="storage", resources=res)
    return res


async def test_adds_resource(hass):
    res = await _setup(hass)
    await async_register_card(hass, "1.0")
    assert [(r["type"], r["url"]) for r in res.async_items()] == [
        ("module", "/energy_scene_static/energy-scene-card.js?v=1.0")]
    await async_register_card(hass, "1.0")  # idempotent
    assert len(res.async_items()) == 1


async def test_updates_manual_resource_and_removes_dupes(hass):
    res = await _setup(hass, [
        {"res_type": "module", "url": "/energy_scene_static/energy-scene-card.js?v=0.3.0"},
        {"res_type": "js", "url": "/energy_scene_static/energy-scene-card.js"},
        {"res_type": "module", "url": "/local/other-card.js"},
    ])
    await async_register_card(hass, "1.0")
    urls = sorted(r["url"] for r in res.async_items())
    assert urls == ["/energy_scene_static/energy-scene-card.js?v=1.0", "/local/other-card.js"]


async def test_yaml_mode_falls_back(hass):
    hass.data["lovelace"] = SimpleNamespace(resource_mode="yaml", resources=MagicMock(spec=[]))
    with patch("custom_components.energy_scene.resource.add_extra_js_url") as extra:
        await async_register_card(hass, "1.0")
    extra.assert_called_once()
