"""Unit tests for the Home Assistant independent parts (run: uv run --with pytest --with aiohttp pytest)."""
import importlib
import json
import re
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


# ---------------------------------------------------------------- other countries
src = importlib.import_module("energy_scene.sources")
countries = importlib.import_module("energy_scene.countries")


def _fx(name):
    return json.loads((FIX / name).read_text())


def test_energy_charts_power_germany():
    p = src.parse_energy_charts_power(_fx("ec_power_de.json"))
    assert p["nuclear"] is None  # no nuclear series for Germany
    assert p["measured_at"] == "2026-12-18T16:00:00+00:00"
    parts = sum(p[k] or 0 for k in ("hydro", "wind", "solar", "fossil", "other"))
    assert abs(p["production"] - parts) < 1
    assert 30_000 < p["consumption"] < 100_000 and p["fossil"] > 0


def test_energy_charts_skips_implausible_values():
    p = src.parse_energy_charts_power(_fx("ec_power_pl.json"))  # from 13:00 the feed holds ~800 GW of gas
    assert p["production"] < src.MAX_MW and p["consumption"] < src.MAX_MW
    assert p["measured_at"] < "2026-12-18T13:00:00+00:00"


def test_energy_charts_flows_sign_and_units():
    f = src.parse_energy_charts_flows(_fx("ec_cbpf_de.json"), "DE")
    assert f["countries"]["FR"] == -3959.0  # +3.959 GW into Germany = Germany imports
    assert f["countries"]["CZ"] == 1189.0
    assert round(sum(f["countries"].values()), 1) == f["net_export"]
    # 15:45 is unfinished (Poland, Denmark and Sweden read 0.0), so 15:30 is used
    assert f["flow_measured_at"] == "2026-12-18T15:30:00+00:00"


def test_energy_charts_flows_skip_unfinished_zero_steps():
    f = src.parse_energy_charts_flows(_fx("ec_cbpf_pl.json"), "PL")
    assert f["flow_measured_at"] == "2026-12-18T15:15:00+00:00"
    assert all(v != 0 for v in f["countries"].values())
    assert f["countries"]["SE"] == -486.0  # Statnett showed about 490 MW from SE4 to Poland


def test_rte_france():
    r = src.parse_rte(_fx("rte.json"))
    s = svk.summarise(r, r)
    assert r["measured_at"].endswith("+00:00") and r["nuclear"] > 20_000
    assert set(r["countries"]) <= {"GB", "ES", "IT", "CH", "DEBE"} and "DEBE" in r["countries"]
    assert r["net_export"] == round(sum(r["countries"].values()), 1)
    assert s["fossil_free_share"] == round(100 * (r["production"] - r["fossil"]) / r["production"], 1)


def test_statnett_flows_for_every_nordic_home():
    rows = _fx("flow_nordic.json")
    se, fi, no = (svk.parse_flows(rows, c) for c in ("SE", "FI", "NO"))
    assert se["countries"]["FI"] == -fi["countries"]["SE"]
    assert "GB" in no["countries"] and "EN" not in no["countries"]  # North Sea Link end is called EN
    for home in ("SE", "NO", "FI", "DK", "EE", "LV", "LT"):
        f = svk.parse_flows(rows, home)
        assert home not in f["countries"]
        assert abs(sum(f["countries"].values()) - f["net_export"]) < 0.5  # rounding per link


def test_overview_other_columns():
    for c in ("NO", "FI", "DK"):
        o = svk.parse_overview(_fx("overview.json"), c)
        assert o["production"] and o["consumption"], c


def test_country_tables_are_complete():
    every = set(countries.PROVIDERS) | {n for ns in countries.NEIGHBOURS.values() for n in ns}
    assert every <= set(countries.NAMES)
    assert set(countries.NEIGHBOURS) == set(countries.PROVIDERS) - {"SK", "HU", "SI", "HR", "RO", "BG", "GR", "LU"}
    layout = (ROOT / "custom_components/energy_scene/frontend/layout.js").read_text()
    names = importlib.import_module("energy_scene.names").NAMES
    for code in every:
        for lang, table in names.items():
            assert table.get(code), f"{lang} name for {code} missing, run scripts/gen_i18n.py"
        if len(code) == 2:
            assert f"  {code}:" in layout.split("export const FLAGS")[1].split("};")[0], f"flag for {code} missing"
    for home, first in re.findall(r"(\w\w): \"(\w+)\"", layout.split("const LEFT")[1].split("};")[0]):
        assert first in countries.NEIGHBOURS[home], (home, first)
    sv = json.loads((ROOT / "custom_components/energy_scene/translations/sv.json").read_text())
    assert set(sv["selector"]["grid_country"]["options"]) == {"none"} | {c.lower() for c in countries.PROVIDERS}


def test_summarise_fossil_free_lower_bound_without_fossil_split():
    s = svk.summarise({"production": 100.0, "nuclear": 30.0, "hydro": 40.0, "wind": 10.0, "other": 20.0}, {})
    assert s["fossil_free_share"] == 80.0 and s["wind_share"] == 10.0
    s = svk.summarise({"production": 100.0, "fossil": 25.0}, {})
    assert s["fossil_free_share"] == 75.0


def test_every_translation_is_complete():
    def keys(d, p=()):
        return {k for key, v in d.items() for k in (keys(v, p + (key,)) if isinstance(v, dict) else {p + (key,)})}
    base = json.loads((ROOT / "custom_components/energy_scene/strings.json").read_text())
    files = sorted((ROOT / "custom_components/energy_scene/translations").glob("*.json"))
    assert len(files) >= 2
    for f in files:
        assert keys(json.loads(f.read_text())) == keys(base), f.name
    js = (ROOT / "custom_components/energy_scene/frontend/i18n.js").read_text()
    for f in files:
        lang = f.stem if f.stem != "pt-BR" else "pt"
        assert f'"{lang}": {{' in js, f"card labels for {lang} missing"


def test_language_fallbacks():
    assert countries.pick_language("pt-BR", {"en": 1, "pt": 1}) == "pt"
    assert countries.pick_language("nn", {"en": 1, "nb": 1}) == "nb"
    assert countries.pick_language("zh-Hans", {"en": 1}) == "en"
    assert countries.system_name("SE", "sv") == "Sveriges elsystem"
    assert countries.name("DE", "sv") == "Tyskland"
