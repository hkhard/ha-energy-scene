"""Home Assistant integration tests: config flow with generation + preview, reconfigure, sensors."""
import json
import pathlib
from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType

from custom_components.energy_scene import svk
from custom_components.energy_scene.const import DOMAIN
from custom_components.energy_scene.scene import SceneResult

FIX = pathlib.Path(__file__).parents[1] / "fixtures"
JPEG = b"\xff\xd8\xff\xe0" + b"0" * 100


def grid_data():
    return svk.summarise(svk.parse_overview(json.loads((FIX / "overview.json").read_text())),
                         svk.parse_flows(json.loads((FIX / "flow.json").read_text())))


async def fake_pipeline(*args, **kwargs):
    return SceneResult(images={"day": JPEG, "dusk": JPEG, "night": JPEG},
                       features={"house": [30, 60], "turbines": [{"hub": [20, 10], "r": 5}]},
                       photos={"satellite_z20.png": b"\x89PNG"}, location={"latitude": 1, "longitude": 2})


@pytest.fixture(autouse=True)
def no_frontend(hass):
    # the real frontend needs the hass_frontend package; pretend it (and http) are loaded
    from unittest.mock import AsyncMock, MagicMock
    hass.config.components.update({"frontend", "http", "lovelace"})
    hass.http = MagicMock(async_register_static_paths=AsyncMock())
    with patch("custom_components.energy_scene.async_register_card"), \
         patch("custom_components.energy_scene.statnett.SwedenGridCoordinator._async_update_data",
               side_effect=lambda *a: grid_data()):
        yield


async def _run_flow(hass, flow_id, entities):
    r = await hass.config_entries.flow.async_configure(flow_id, {
        "google_api_key": "g", "image_provider": "gemini"})
    assert r["step_id"] == "location"
    r = await hass.config_entries.flow.async_configure(flow_id, {
        "location": {"latitude": 59.3, "longitude": 18.0, "radius": 40}, "sweden_grid": True})
    assert r["step_id"] == "entities"
    return await hass.config_entries.flow.async_configure(flow_id, entities)


async def test_full_setup_generates_previews_and_creates_entry(hass):
    hass.states.async_set("sensor.solar", "1200", {"unit_of_measurement": "W"})
    with patch("custom_components.energy_scene.scene.run_pipeline", side_effect=fake_pipeline):
        r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        assert r["step_id"] == "user"
        r = await _run_flow(hass, r["flow_id"], {"solar_power": "sensor.solar"})
        assert r["type"] == FlowResultType.SHOW_PROGRESS
        await hass.async_block_till_done()
        r = await hass.config_entries.flow.async_configure(r["flow_id"])
        assert r["type"] == FlowResultType.FORM and r["step_id"] == "preview"
        assert r["description_placeholders"]["day"].startswith("/energy_scene_files/scene-")
        assert r["description_placeholders"]["day"].endswith("-day.jpg")
        # the preview URLs must be served already, before the entry (and async_setup) exists
        served = [c.url_path for call in hass.http.async_register_static_paths.call_args_list for c in call.args[0]]
        assert "/energy_scene_files" in served
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"action": "accept"})
    assert r["type"] == FlowResultType.CREATE_ENTRY
    await hass.async_block_till_done()

    manifest = json.loads(pathlib.Path(hass.config.path("www/energy_scene/scene.json")).read_text())
    assert manifest["images"]["night"].endswith("-night.jpg")
    assert manifest["entities"] == {"solar_power": "sensor.solar"}
    assert "exchange_no" in manifest["grid"] and "net_export" in manifest["grid"]
    no = hass.states.get(manifest["grid"]["exchange_no"])
    assert no is not None and no.attributes["unit_of_measurement"] == "MW"
    assert float(hass.states.get(manifest["grid"]["production"]).state) > 0


async def test_redraw_discards_candidate_and_reconfigure_keeps_scene(hass):
    with patch("custom_components.energy_scene.scene.run_pipeline", side_effect=fake_pipeline):
        r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        r = await _run_flow(hass, r["flow_id"], {})
        await hass.async_block_till_done()
        r = await hass.config_entries.flow.async_configure(r["flow_id"])
        first = r["description_placeholders"]["day"]
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"action": "redraw", "extra_prompt": "summer"})
        assert r["type"] == FlowResultType.SHOW_PROGRESS
        await hass.async_block_till_done()
        r = await hass.config_entries.flow.async_configure(r["flow_id"])
        assert r["step_id"] == "preview"
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"action": "accept"})
        await hass.async_block_till_done()
    entry = hass.config_entries.async_entries(DOMAIN)[0]
    assert entry.data["extra_prompt"] == "summer"

    # reconfigure: change entities only, keep the scene
    r = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_RECONFIGURE, "entry_id": entry.entry_id})
    assert r["step_id"] == "user"
    r = await _run_flow(hass, r["flow_id"], {"ev_power": "sensor.ev", "regenerate": False})
    assert r["type"] == FlowResultType.ABORT and r["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    manifest = json.loads(pathlib.Path(hass.config.path("www/energy_scene/scene.json")).read_text())
    assert manifest["entities"] == {"ev_power": "sensor.ev"}
    assert first not in json.dumps(manifest)  # the discarded first draft is gone


async def test_generation_error_offers_retry(hass):
    from custom_components.energy_scene.generator import SceneError

    async def boom(*a, **k):
        raise SceneError("quota exceeded")

    with patch("custom_components.energy_scene.scene.run_pipeline", side_effect=boom):
        r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        r = await _run_flow(hass, r["flow_id"], {})
        await hass.async_block_till_done()
        r = await hass.config_entries.flow.async_configure(r["flow_id"])
    assert r["step_id"] == "failed" and r["description_placeholders"]["error"] == "quota exceeded"
