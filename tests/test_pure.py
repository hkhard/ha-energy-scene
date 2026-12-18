"""Unit tests for the Home Assistant independent parts (run: uv run --with pytest --with aiohttp pytest)."""
import importlib
import json
import pathlib
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
pkg = types.ModuleType("energy_scene")
pkg.__path__ = [str(ROOT / "custom_components" / "energy_scene")]
sys.modules.setdefault("energy_scene", pkg)
svk = importlib.import_module("energy_scene.svk")
gen = importlib.import_module("energy_scene.generator")
FIX = ROOT / "tests" / "fixtures"


def test_overview_parses_sweden_column():
    o = svk.parse_overview(json.loads((FIX / "overview.json").read_text()))
    for k in ("production", "consumption", "nuclear", "hydro", "wind"):
        assert isinstance(o[k], float) and o[k] >= 0, k
    assert o["production"] > o["nuclear"]


def test_flows_sign_convention():
    rows = [
        {"OutAreaElspotId": "FI", "InAreaElspotId": "SE1", "Value": -1000.0},  # SE1 -> FI: export
        {"OutAreaElspotId": "LT", "InAreaElspotId": "SE4", "Value": 500.0},    # LT -> SE4: import
        {"OutAreaElspotId": "SE4", "InAreaElspotId": "PL", "Value": 300.0},    # SE4 -> PL: export
        {"OutAreaElspotId": "SE3", "InAreaElspotId": "SE4", "Value": 9999.0},  # internal, ignored
        {"OutAreaElspotId": "NO1", "InAreaElspotId": "NO2", "Value": 50.0},    # not Swedish
    ]
    f = svk.parse_flows(rows)
    assert f["countries"]["FI"] == 1000.0
    assert f["countries"]["LT"] == -500.0
    assert f["countries"]["PL"] == 300.0
    assert f["export"] == 1300.0 and f["import"] == 500.0 and f["net_export"] == 800.0
    assert set(f["links"]) == {"SE1-FI", "SE4-LT", "SE4-PL"}


def test_flows_real_fixture_balances():
    f = svk.parse_flows(json.loads((FIX / "flow.json").read_text()))
    assert round(sum(f["countries"].values()), 1) == round(f["net_export"], 1)


def test_normalise_features_converts_yx_to_percent():
    raw = {"car": [800, 300], "turbines": [{"hub": [100, 200], "base": [300, 200]}],
           "water": [[[500, 500], [500, 900], [900, 900]]], "waterfalls": [[200, 400, 300, 500]],
           "windows": [[600, 250], "bad"], "nuclear": None}
    f = gen.normalise_features(raw)
    assert f["car"] == [30.0, 80.0]
    assert f["turbines"][0]["hub"] == [20.0, 10.0]
    assert f["turbines"][0]["r"] == round(20 * 0.38, 2)
    assert f["water"][0][0] == [50.0, 50.0]
    assert f["waterfalls"][0] == [40.0, 20.0, 50.0, 30.0]
    assert f["windows"] == [[25.0, 60.0]]
    assert "nuclear" not in f


def test_image_ext():
    assert gen.image_ext(b"\xff\xd8\xff\xe0....") == "jpg"
    assert gen.image_ext(b"\x89PNG....") == "png"


def test_house_photos_and_coordinates_stay_private(tmp_path):
    scene = importlib.import_module("energy_scene.scene")
    pub, priv = tmp_path / "www", tmp_path / "private"
    res = scene.SceneResult(images={"day": b"\xff\xd8\xff" + b"0" * 10}, features={"house": [1, 2]},
                            photos={"streetview.jpg": b"x"}, location={"latitude": 59.1, "longitude": 18.2})
    m = scene.save_candidate(str(pub), "/f", res, str(priv))
    assert "location" not in m
    assert not [n for n in __import__("os").listdir(pub) if "-src-" in n]
    assert (priv / f"{m['stem']}-src-streetview.jpg").exists()
    # an old public source photo and published coordinates (<= 0.3.1) are migrated away
    (pub / f"{m['stem']}-src-old.png").write_bytes(b"y")
    scene.write_manifest(str(pub), {**m, "location": {"latitude": 1}}, True, str(priv))
    assert "location" not in (pub / "scene.json").read_text()
    assert (priv / f"{m['stem']}-src-old.png").exists() and not (pub / f"{m['stem']}-src-old.png").exists()


def test_timestamps_are_iso_utc():
    o = svk.parse_overview(json.loads((FIX / "overview.json").read_text()))
    assert o["measured_at"] is None or o["measured_at"].endswith("+00:00")
    f = svk.parse_flows([{"OutAreaElspotId": "SE3", "InAreaElspotId": "NO1", "Value": 5.0, "MeasureDate": 1797613079000.0}])
    assert f["flow_measured_at"] == "2026-12-18T16:57:59+00:00"
    assert svk._iso("2026-12-18T16:30:00.0000000+00:00") == "2026-12-18T16:30:00+00:00"
    assert svk._iso("2026-12-18T17:30:00+01:00") == "2026-12-18T16:30:00+00:00"
    assert svk._iso("garbage") is None and svk._iso(None) is None
