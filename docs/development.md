# Developing

## Repository layout

```
custom_components/energy_scene/   the integration (what gets installed)
  __init__.py config_flow.py scene.py generator.py const.py
  countries.py svk.py sources.py grid.py sensor.py files.py resource.py
  frontend/                       the card: energy-scene-card.js, layout.js, ambient.js
  translations/ en.json sv.json   UI strings (strings.json is the English source)
  services.yaml manifest.json
docs/                             architecture, this file, user guide, demo.gif
examples/                         demo.html, demo scene, dashboard.yaml, svk-snapshot.json
scripts/                          gen_demo_scene.py, redetect.py, ha-install.sh, ha-update.sh
tests/                            test_pure.py (no HA), ha/ (pytest-homeassistant-custom-component)
```

## Prerequisites

- [uv](https://docs.astral.sh/uv/). All commands below use `uv run` with throwaway environments,
  so there is no virtualenv to manage.
- Python 3.13 for the Home Assistant tests (uv downloads it).
- Node.js (optional) for `node --check` on the card modules.
- A Gemini API key in `GEMINI_API_KEY` for the scripts that call the API.

## Tests

```bash
# fast, no Home Assistant: grid parsers for every source, country tables, features, files
uv run --with pytest --with aiohttp pytest -q tests/test_pure.py

# Home Assistant: config flow with progress + preview, reconfigure, sensors, Lovelace resource
uv run --python 3.13 --with pytest-homeassistant-custom-component \
  pytest -q tests/ha -p no:cacheprovider -o asyncio_mode=auto

# syntax check of the card modules
for f in custom_components/energy_scene/frontend/*.js; do node --check "$f"; done

# card in headless Chrome: live updates, scene.json reload, error isolation, reattach
sh scripts/test-card.sh
```

`tests/frontend/update.html` drives the real card with a fake `hass` and a fake `fetch` for
`scene.json`, and prints PASS/FAIL lines that `test-card.sh` reads from the dumped DOM.

The HA tests mock `run_pipeline` (no network) and fake `hass.http`, because the real frontend
component needs the `hass_frontend` package. `GridCoordinator._fetch` is patched to parse the
real responses saved in `tests/fixtures/`: Statnett (`overview.json`, `flow.json`,
`flow_nordic.json`), RTE (`rte.json`) and Energy-Charts (`ec_power_de.json`, `ec_cbpf_de.json`,
`ec_power_pl.json` and `ec_cbpf_pl.json` with real source glitches).

To check the live sources by hand, call the pure parsers with `aiohttp` (see `sources.py` for
the URLs). Energy-Charts answers 429 when asked too often, so leave a few seconds between calls.

## Working on the card

The card is plain ES modules with no build step. Use the demo page:

```bash
python3 -m http.server 8000
open http://localhost:8000/examples/demo.html
```

`demo.html` imports the card straight from `custom_components/energy_scene/frontend/`, feeds it
a fake `hass` object (Swedish locale, simulated grid values from `examples/svk-snapshot.json`)
and has controls for sun elevation, weather, wind and a toggle that simulates changing grid flows. Reload the page
after editing a module. To test against real Home Assistant, see *Testing on a real Home Assistant*
below.

### Regenerating the demo scene

```bash
GEMINI_API_KEY=... uv run --with aiohttp scripts/gen_demo_scene.py examples/scene [photo ...]
GEMINI_API_KEY=... uv run --with aiohttp scripts/redetect.py examples/scene   # detection only, ~10 s
```

`gen_demo_scene.py` runs the real pipeline with a descriptive prompt (or your own photos) and
costs one drawing. `redetect.py` only reruns feature detection, which is handy after editing
`DETECT_PROMPT` or `normalise_features`.

## Working on prompts

All prompts are in `const.py`:

| Prompt | Used for |
|---|---|
| `STYLE_PROMPT` | The look: polished 3D diorama illustration |
| `DEFAULT_PROMPT` | Day scene from the photos (`build_prompt` adds Street View and extra wishes) |
| `CLEAN_PROMPT` | Removes rotor blades and smoke so the card can animate them |
| `VARIANT_PROMPTS` | `dusk`, `night`: relight only, same composition |
| `DETECT_PROMPT` | JSON feature extraction, `[y, x]` in 0 to 1000 |

When you change `DETECT_PROMPT`, update `normalise_features` and `test_normalise_features_*`
together, and remember that `layout.js` and `ambient.js` consume the result.

## Testing on a real Home Assistant

The owner's box runs the integration from a git checkout (see
[user guide chapter 3](user/03-installation.md)), which follows `main`. After pushing:

```sh
sh /config/energy-scene-src/scripts/ha-update.sh     # in the HA Terminal add-on
```

Then hard-reload the browser. For quick card-only iterations you can also copy the frontend
files over SSH into `/config/energy-scene-src/custom_components/energy_scene/frontend/`. Static
files are read from disk on every request, so no restart is needed for card changes. Bump the
version, or reload with the cache disabled, so the browser does not keep the old module.

Useful places on the box:

| Path | What |
|---|---|
| `/config/www/energy_scene/scene.json` | Active manifest |
| `/config/energy_scene_sources/` | Source photos of the last drawing |
| `/config/.storage/core.config_entries` | Entry data (keys, location, entity mapping) |
| `/config/.storage/lovelace_resources` | Registered card resource |
| Settings → System → Logs, filter `energy_scene` | Pipeline warnings and errors |

## Conventions

- **Keep the pure modules pure.** `scene.py`, `generator.py`, `countries.py`, `svk.py`, `sources.py`
  and `const.py` must not
  import `homeassistant`. Scripts and `test_pure.py` rely on that.
- **Blocking I/O goes through the executor** (`hass.async_add_executor_job`). File writes in
  `scene.py` are synchronous on purpose.
- **User-facing errors** are `generator.SceneError` with a message that says what to do
  (see `_gemini_error`).
- **Strings**: add new UI text to `strings.json`, `translations/en.json` **and**
  `translations/sv.json`. Card labels are in `layout.js` `NAMES` (`en` and `sv`).
- **Sign conventions**: house grid + import / − export, battery + charge / − discharge, country
  exchange + export from the home country. Flows run forward for positive values.
- **Coordinates**: percent of the image, `[x, y]`, everywhere outside `generator.py`.
- **Privacy**: never write coordinates, keys or source photos to `www/`.
- **Docs**: user-visible behaviour changes go into `docs/user/`. Card options go into
  `docs/user/08-customising.md`.
- **Writing style**: no em dashes. Short sentences.

## Releasing

1. Bump the version in all four places:
   - `custom_components/energy_scene/manifest.json` → `"version"`
   - `custom_components/energy_scene/__init__.py` → `VERSION`
   - `custom_components/energy_scene/frontend/energy-scene-card.js` → `VERSION` and the two
     `?v=` import strings
   - `README.md` → *Status*

   Check with `grep -rn "0\.3\." --include=*.py --include=*.js --include=*.json .`
2. Run all tests (above).
3. Commit, tag and push:

   ```bash
   git commit -am "Release vX.Y.Z: ..."
   git tag vX.Y.Z
   git push origin main --tags
   ```

   `.github/workflows/release.yml` checks that the tag matches `manifest.json` and creates the
   GitHub release. HACS offers that release as an update. If the workflow did not run (for
   example when the workflow file and the tag arrive in the same push), create it by hand:
   `gh release create vX.Y.Z --generate-notes --verify-tag`.

4. Check that the *Validate* workflow is green (hassfest, HACS action, tests).
5. Update the box (HACS or `ha-update.sh`) and verify: setup or Reconfigure preview, the card
   loads, Resources shows the new `?v=`, and the grid sensors update.

hassfest can also run locally (Docker, amd64 image):

```bash
docker run --rm --platform linux/amd64 -v "$PWD":/github/workspace \
  ghcr.io/home-assistant/hassfest --integration-path /github/workspace/custom_components/energy_scene
```

## Debugging tips

| Symptom | Look at |
|---|---|
| Flow ends on *failed* | The error text, then `generator.py` for the failing call. Gemini responses without an image raise `SceneError` with the model's text |
| Bad positions | `scene.json` features. Rerun `redetect.py` locally on the same image |
| Card does not update | Browser devtools console. The card logs `ENERGY-SCENE-CARD <version>` on load |
| Rotors drawn twice | `features.static_parts` should be `true` when clean-up failed |
| Grid sensors unavailable | `curl` the country's source from the box: `https://driftsdata.statnett.no/restapi/PhysicalFlowMap/GetFlow`, the RTE URL or `https://api.energy-charts.info/public_power?country=de` |
| A new country | Add it to `countries.py` (`NAMES`, `PROVIDERS`, `NEIGHBOURS`, `ALIASES`), and to `layout.js` (`COUNTRY`, `FLAGS`, `LEFT`, `WIND_MAX`). Regenerate the `grid_country` options in `strings.json` and both translations. `test_country_tables_are_complete` checks that they agree |
