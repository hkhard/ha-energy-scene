"""Generate a demo scene set (day/dusk/night + features) with the integration's own pipeline.

usage: GEMINI_API_KEY=... uv run --with aiohttp scripts/gen_demo_scene.py [out_dir] [photo ...]
Writes <out_dir>/scene.json plus images (default: examples/scene).
"""
import asyncio, importlib, logging, os, pathlib, sys, types

root = pathlib.Path(__file__).resolve().parents[1] / "custom_components"
pkg = types.ModuleType("energy_scene"); pkg.__path__ = [str(root / "energy_scene")]
sys.modules["energy_scene"] = pkg
const = importlib.import_module("energy_scene.const")
scene = importlib.import_module("energy_scene.scene")
import aiohttp

DEMO = (
    "A two-storey white Swedish wooden villa with a red tiled gable roof covered in solar "
    "panels on both roof faces, one dormer, an attached garage with a flat solar roof, a "
    "white electric SUV in the driveway and a wallbox charger. Snowy winter day. The house "
    "sits large in the lower-left third. Behind it: snowy hills with five wind turbines on "
    "the left, a hydro power dam with white water in the centre, a small solar farm and a "
    "district heating plant with a tall chimney, a nuclear power plant with two cooling "
    "towers on the right shore of a calm blue lake, steel lattice pylons with power lines "
    "crossing the scene and one line leading down to the house. "
)


async def main():
    logging.basicConfig(level=logging.INFO)
    out = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "examples/scene")
    photos = {pathlib.Path(p).name: pathlib.Path(p).read_bytes() for p in sys.argv[2:]}
    key = os.environ["GEMINI_API_KEY"]
    async with aiohttp.ClientSession() as s:
        res = await scene.run_pipeline(
            s, provider="gemini", image_key=key, model=os.environ.get("MODEL"),
            photos=photos, prompt=None if photos else DEMO + const.DEFAULT_PROMPT.split("river. ", 1)[1])
    manifest = scene.save_candidate(str(out), ".", res)
    scene.write_manifest(str(out), manifest)
    print("images:", manifest["images"], "\nfeatures:", {k: (len(v) if isinstance(v, list) else v) for k, v in manifest["features"].items()},
          "\nwarnings:", manifest["warnings"])

asyncio.run(main())
