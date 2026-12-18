# AGENTS.md

Instructions for AI coding agents (and humans in a hurry) working in this repository.

## What this is

A Home Assistant custom integration **plus** a Lovelace card:

- The integration turns Google Maps photos of the user's house into an illustrated diorama (Gemini
  or OpenAI). It creates day, dusk and night images, detects features in them and writes
  `/config/www/energy_scene/scene.json`. It also polls one country's power system (28
  European countries, from Statnett, RTE or Energy-Charts) and exposes about 18 sensors.
- The card (`type: custom:energy-scene-card`) renders that scene with live boxes, animated flows
  and ambient animation.

Read [docs/architecture.md](docs/architecture.md) before changing anything structural.

## Map

| Need to change | File |
|---|---|
| Setup / reconfigure steps, preview | `custom_components/energy_scene/config_flow.py` |
| Drawing pipeline, file handling | `scene.py` (pure, no HA imports) |
| HTTP calls to Google / OpenAI, error messages | `generator.py` (pure) |
| Prompts, defaults, paths | `const.py` |
| Grid parsing / sensors | `countries.py`, `svk.py`, `sources.py` (all pure), `grid.py`, `sensor.py` |
| Setup, action, static paths, resource | `__init__.py`, `files.py`, `resource.py` |
| UI text | `strings.json` + `translations/en.json` + `translations/sv.json` (all three) |
| Card rendering and options | `frontend/energy-scene-card.js` |
| Automatic layout, labels, flags | `frontend/layout.js` |
| Sun, weather, rotors, smoke, water | `frontend/ambient.js` |
| User documentation | `docs/user/*.md` (option reference: `08-customising.md`) |

## Commands

```bash
uv run --with pytest --with aiohttp pytest -q tests/test_pure.py
uv run --python 3.13 --with pytest-homeassistant-custom-component pytest -q tests/ha -p no:cacheprovider -o asyncio_mode=auto
for f in custom_components/energy_scene/frontend/*.js; do node --check "$f"; done
sh scripts/test-card.sh        # headless Chrome: live updates, scene reload, error isolation
python3 -m http.server 8000   # then open /examples/demo.html for the card
```

All four checks must pass before committing. The HA tests take a few seconds.

## Rules

1. **Pure modules stay pure.** Never import `homeassistant` in `scene.py`, `generator.py`,
   `countries.py`, `svk.py`, `sources.py` or `const.py`.
2. **No blocking I/O in the event loop.** Wrap file operations in `hass.async_add_executor_job`.
3. **Never touch the active scene before the user accepts.** Drafts are written as candidates
   (`save_candidate`) and only `write_manifest` activates them.
4. **Privacy.** Nothing under `www/` may contain API keys, coordinates or source photos. Source
   photos go to `SOURCES_DIR`.
5. **Translations.** Every new config-flow string goes into all three JSON files. Card labels go
   into both languages in `layout.js` `NAMES`.
6. **Sign conventions** (do not change them silently): grid + import, battery + charge, country
   exchange + export from the home country, flows run forward when positive.
7. **Coordinates** are `[x, y]` percent of the image outside `generator.py`. Gemini returns
   `[y, x]` 0 to 1000. Only `normalise_features` converts.
8. **Version bump** in four places when releasing: `manifest.json`, `__init__.py` `VERSION`, the
   card's `VERSION` and its two `?v=` imports, and `README.md`. The `?v=` drives browser cache
   busting through the auto-registered Lovelace resource.
9. **Card options** are documented in `docs/user/08-customising.md`. Keep it in sync.
10. **Tests with behaviour.** New backend behaviour gets a test in `tests/test_pure.py` (pure) or
    `tests/ha/` (flow, setup, sensors). Mock the network. Never call real APIs in tests.
11. **Style.** No em dashes in code comments, docs or UI strings. Keep user-facing errors
    actionable (say what to do, as in `generator._gemini_error`).
12. **Don't commit secrets** or real photos of a user's house. `examples/scene/` is a synthetic
    demo.

## Deployment

The repo `hkhard/ha-energy-scene` is **public** (MIT) and installs as a HACS custom repository
(`hacs.json`, `brand/icon.png`, sorted `manifest.json`). `.github/workflows/validate.yml` runs
hassfest, the HACS action and the tests on every push. Never commit API keys, coordinates,
addresses or real photos of the house. Generated illustrations are fine.

Releasing: bump the version in `manifest.json`, `__init__.py` `VERSION`, the card's `VERSION`
and both `?v=` imports, and `README.md`. Commit, then `git tag vX.Y.Z && git push origin HEAD
--tags`. `.github/workflows/release.yml` checks the tag against `manifest.json` and creates the
GitHub release that HACS offers as an update.

The user's box runs a git checkout updated with `scripts/ha-update.sh` (it may move to HACS).
After pushing a release, tell the user to update (HACS: Settings → Updates; script:
`sh /config/energy-scene-src/scripts/ha-update.sh`), restart, and hard-reload the browser.

## Gotchas learned the hard way

- During the **first** config flow, `async_setup` has not run, so static paths must be registered
  from the flow too (`files.async_register_files`). Otherwise preview images 404.
- `add_extra_js_url` only reaches browsers that load the page afterwards. The integration
  therefore registers a real Lovelace resource (`resource.py`) and waits for
  `EVENT_HOMEASSISTANT_STARTED` if needed.
- A Google Maps key often lacks the Generative Language API, which gives a 403 when the image key
  is left blank. `_gemini_error` explains this to the user.
- Gemini image models have no free tier (429 without billing).
- A card that throws in one box used to freeze every box after it. `_update` now isolates each
  node and flow with `_safe`. Keep it that way.
- `scene.json` changes (Reconfigure, redraw) are picked up by polling it every 60 s and on tab
  focus. The comparison is on the raw text, so unchanged files do not rebuild the card.
- Statnett production is per 15 min with a ~30 min lag. Flows are per minute. Energy-Charts is 1
  to 5 hours late. Do not "fix" slow numbers, show `measured_at` instead.
- Energy-Charts' newest step is often unfinished (borders read 0.0) or wrong (Poland's 800 GW).
  The parsers skip such steps. Do not poll it faster than every 10 minutes, it returns 429.
- Sensor unique ids are `<entry_id>_<country>_<key>`. Sweden's must stay `_se_` so 0.3.x users
  keep their entity ids. Translation keys and selector option keys must be lower case
  (hassfest).
- Image models like to add turbine blades and smoke back. `CLEAN_PROMPT` removes them, and
  `static_parts` signals when that failed.
