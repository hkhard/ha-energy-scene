"""Re-run only the feature detection for an existing scene.json (cheap, ~10 s).

usage: GEMINI_API_KEY=... uv run --with aiohttp scripts/redetect.py examples/scene
"""
import asyncio, importlib, json, os, pathlib, sys, types

root = pathlib.Path(__file__).resolve().parents[1] / "custom_components"
pkg = types.ModuleType("energy_scene"); pkg.__path__ = [str(root / "energy_scene")]
sys.modules["energy_scene"] = pkg
gen = importlib.import_module("energy_scene.generator")
import aiohttp


async def main():
    d = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "examples/scene")
    m = json.loads((d / "scene.json").read_text())
    day = (d / pathlib.Path(m["images"]["day"]).name).read_bytes()
    async with aiohttp.ClientSession() as s:
        feats = await gen.detect_features(s, os.environ["GEMINI_API_KEY"], day)
    if m["features"].get("static_parts"):
        feats["static_parts"] = True
    m["features"] = feats
    (d / "scene.json").write_text(json.dumps(m, ensure_ascii=False, indent=1))
    print({k: (len(v) if isinstance(v, list) else v) for k, v in feats.items()})

asyncio.run(main())
