"""Home Assistant integration tests: config flow with generation + preview, reconfigure, sensors."""
import json
import pathlib
from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.data_entry_flow import FlowResultType

from custom_components.energy_scene import sources, svk
from custom_components.energy_scene.const import DOMAIN
from custom_components.energy_scene.scene import SceneResult

FIX = pathlib.Path(__file__).parents[1] / "fixtures"
JPEG = b"\xff\xd8\xff\xe0" + b"0" * 100


def _fx(name):
    return json.loads((FIX / name).read_text())


def grid_data(country="SE"):
    if country == "FR":
        r = sources.parse_rte(_fx("rte.json"))
        return svk.summarise(r, r)
    if country == "DE":
        return svk.summarise(sources.parse_energy_charts_power(_fx("ec_power_de.json")),
                             sources.parse_energy_charts_flows(_fx("ec_cbpf_de.json"), "DE"))
    return svk.summarise(svk.parse_overview(_fx("overview.json"), country), svk.parse_flows(_fx("flow.json"), country))


async def _fake_fetch(self):
    return grid_data(self.country)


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
         patch("custom_components.energy_scene.grid.GridCoordinator._fetch", _fake_fetch):
        yield


async def _run_flow(hass, flow_id, entities):
    r = await hass.config_entries.flow.async_configure(flow_id, {
        "google_api_key": "g", "image_provider": "gemini"})
    assert r["step_id"] == "location"
    r = await hass.config_entries.flow.async_configure(flow_id, {
        "location": {"latitude": 59.3, "longitude": 18.0, "radius": 40}, "grid_country": "se"})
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
    assert r["type"] == FlowResultType.MENU and r["step_id"] == "reconfigure"
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {"next_step_id": "user"})
    assert r["step_id"] == "user"
    r = await _run_flow(hass, r["flow_id"], {"ev_power": "sensor.ev", "regenerate": False})
    assert r["type"] == FlowResultType.ABORT and r["reason"] == "reconfigure_successful"
    await hass.async_block_till_done()
    manifest = json.loads(pathlib.Path(hass.config.path("www/energy_scene/scene.json")).read_text())
    assert manifest["entities"] == {"ev_power": "sensor.ev"}
    assert first not in json.dumps(manifest)  # the discarded first draft is gone


async def _setup_with_scene(hass):
    with patch("custom_components.energy_scene.scene.run_pipeline", side_effect=fake_pipeline):
        r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
        r = await _run_flow(hass, r["flow_id"], {"solar_power": "sensor.solar", "ev_power": "sensor.ev"})
        await hass.async_block_till_done()
        r = await hass.config_entries.flow.async_configure(r["flow_id"])
        await hass.config_entries.flow.async_configure(r["flow_id"], {"action": "accept"})
        await hass.async_block_till_done()
    path = pathlib.Path(hass.config.path("www/energy_scene/scene.json"))
    return hass.config_entries.async_entries(DOMAIN)[0], path, json.loads(path.read_text())["images"]


async def test_reconfigure_devices_only_keeps_the_pictures(hass):
    entry, path, images = await _setup_with_scene(hass)
    with patch("custom_components.energy_scene.scene.run_pipeline", side_effect=AssertionError("no redraw")):
        r = await hass.config_entries.flow.async_init(
            DOMAIN, context={"source": config_entries.SOURCE_RECONFIGURE, "entry_id": entry.entry_id})
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"next_step_id": "devices"})
        assert r["type"] == FlowResultType.FORM and r["step_id"] == "devices"
        r = await hass.config_entries.flow.async_configure(r["flow_id"], {"solar_power": "sensor.pv2", "grid_power": "sensor.grid"})
        assert r["type"] == FlowResultType.ABORT and r["reason"] == "reconfigure_successful"
        await hass.async_block_till_done()
    manifest = json.loads(path.read_text())
    assert manifest["images"] == images
    assert manifest["entities"] == {"solar_power": "sensor.pv2", "grid_power": "sensor.grid"}
    assert entry.data["google_api_key"] == "g" and "ev_power" not in entry.data


async def test_options_change_devices_without_redrawing(hass):
    entry, path, images = await _setup_with_scene(hass)
    with patch("custom_components.energy_scene.scene.run_pipeline", side_effect=AssertionError("no redraw")):
        r = await hass.config_entries.options.async_init(entry.entry_id)
        assert r["type"] == FlowResultType.FORM and r["step_id"] == "init"
        r = await hass.config_entries.options.async_configure(r["flow_id"], {"battery_soc": "sensor.soc"})
        assert r["type"] == FlowResultType.CREATE_ENTRY
        await hass.async_block_till_done()
    manifest = json.loads(path.read_text())
    assert manifest["images"] == images
    assert manifest["entities"] == {"battery_soc": "sensor.soc"}
    assert entry.data["location"]["latitude"] == 59.3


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


async def _setup(hass, data):
    from pytest_homeassistant_custom_component.common import MockConfigEntry
    from custom_components.energy_scene import scene
    out = hass.config.path("www/energy_scene")
    await hass.async_add_executor_job(scene.write_manifest, out, {"images": {"day": "/x.jpg"}, "features": {}}, True, None)
    entry = MockConfigEntry(domain=DOMAIN, data={"google_api_key": "g", "image_provider": "none", **data})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry, json.loads(pathlib.Path(out, "scene.json").read_text())


async def test_old_sweden_entries_keep_their_sensor_ids(hass):
    from homeassistant.helpers import entity_registry as er
    entry, manifest = await _setup(hass, {"sweden_grid": True})  # saved by 0.3.x
    assert manifest["grid_country"] == "SE"
    reg = er.async_get(hass)
    assert reg.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_se_exchange_no") == manifest["grid"]["exchange_no"]
    assert reg.async_get_entity_id("sensor", DOMAIN, f"{entry.entry_id}_se_production") == manifest["grid"]["production"]
    assert "fossil" not in manifest["grid"] and "thermal" in manifest["grid"]


async def test_switching_country_replaces_the_sensors(hass):
    from homeassistant.helpers import entity_registry as er
    entry, manifest = await _setup(hass, {"grid_country": "se"})
    old = manifest["grid"]["exchange_no"]
    hass.config_entries.async_update_entry(entry, data={**entry.data, "grid_country": "fr"})
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    manifest = json.loads(pathlib.Path(hass.config.path("www/energy_scene/scene.json")).read_text())
    assert manifest["grid_country"] == "FR"
    assert {"exchange_debe", "exchange_gb", "nuclear", "fossil", "solar"} <= set(manifest["grid"])
    assert "exchange_no" not in manifest["grid"]
    assert er.async_get(hass).async_get(old) is None  # Swedish sensors are removed, not left unavailable
    assert float(hass.states.get(manifest["grid"]["nuclear"]).state) > 20000
    assert float(hass.states.get(manifest["grid"]["exchange_debe"]).state) != 0


async def test_germany_from_energy_charts_has_no_nuclear_sensor(hass):
    entry, manifest = await _setup(hass, {"grid_country": "de"})
    assert manifest["grid_country"] == "DE"
    assert "nuclear" not in manifest["grid"] and "fossil" in manifest["grid"]
    assert {"exchange_fr", "exchange_nl", "exchange_cz"} <= set(manifest["grid"])
    st = hass.states.get(manifest["grid"]["exchange_fr"])
    assert float(st.state) == -3959.0 and st.attributes["measured_at"] == "2026-12-18T15:30:00+00:00"


async def test_no_grid_country_means_no_sensors(hass):
    entry, manifest = await _setup(hass, {"grid_country": "none"})
    assert manifest["grid"] == {} and manifest["grid_country"] is None


async def test_names_follow_the_home_assistant_language(hass):
    hass.config.language = "de"
    entry, manifest = await _setup(hass, {"grid_country": "de"})
    from homeassistant.helpers import device_registry as dr
    dev = dr.async_get(hass).async_get_device(identifiers={(DOMAIN, f"{entry.entry_id}_de")})
    assert dev.name == "Stromsystem: Deutschland"
    st = hass.states.get(manifest["grid"]["exchange_fr"])
    assert "Frankreich" in st.attributes["friendly_name"]
