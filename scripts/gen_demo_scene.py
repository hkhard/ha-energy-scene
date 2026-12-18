"""Generate the demo scene with the integration's own generator code (no HA needed).

usage: GEMINI_API_KEY=... uv run --with aiohttp scripts/gen_demo_scene.py [out.png] [photo ...]
"""
import asyncio, importlib, os, pathlib, sys, types

root = pathlib.Path(__file__).resolve().parents[1] / "custom_components"
pkg = types.ModuleType("energy_scene"); pkg.__path__ = [str(root / "energy_scene")]
sys.modules["energy_scene"] = pkg
gen = importlib.import_module("energy_scene.generator")
const = importlib.import_module("energy_scene.const")
import aiohttp

DEMO = (
    "A two-storey white Swedish wooden villa with a red tiled gable roof covered in solar "
    "panels on both roof faces, one dormer, an attached garage with a flat solar roof, a "
    "white electric SUV in the driveway and a wallbox charger. Snowy winter day. The house "
    "sits large in the lower-left third. Behind it: snowy hills with five white wind "
    "turbines on the left, a hydro power dam with white water in the centre, a small solar "
    "farm and a district heating plant with a chimney, a nuclear power plant on the right "
    "shore of a calm blue lake, steel lattice pylons with power lines crossing the scene "
    "and one line leading down to the house. "
)


async def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "examples/demo-scene"
    images = {pathlib.Path(p).name: pathlib.Path(p).read_bytes() for p in sys.argv[2:]}
    prompt = (gen.build_prompt(None, any(n.endswith("jpg") for n in images)) if images
              else DEMO + const.STYLE_PROMPT)
    async with aiohttp.ClientSession() as s:
        png = await gen.generate(s, "gemini", os.environ["GEMINI_API_KEY"],
                                 os.environ.get("MODEL"), prompt, images)
    out = str(pathlib.Path(out).with_suffix("." + gen.image_ext(png)))
    pathlib.Path(out).write_bytes(png)
    print("wrote", out, len(png))

asyncio.run(main())
