# Architecture

Energy Scene has two halves that meet in one JSON file:

- **Backend**: a Home Assistant custom integration (Python, `custom_components/energy_scene/`).
  It draws the scene once, at setup or on request, and polls Sweden's grid every minute.
- **Frontend**: a Lovelace card (plain ES modules, no build step,
  `custom_components/energy_scene/frontend/`). It renders the scene, the boxes and the flows, and
  animates everything from live Home Assistant state.
- **Contract**: `scene.json` (the *manifest*), written by the backend to `/config/www/energy_scene/`
  and served at `/energy_scene_files/scene.json`.

```mermaid
flowchart LR
  subgraph Google
    MAPS[Maps Static<br/>Street View<br/>Geocoding]
    GEM[Gemini image<br/>gemini-3-pro-image]
    FLASH[Gemini Flash<br/>feature detection]
  end
  OAI[OpenAI images<br/>optional]
  STN[Statnett driftsdata<br/>every minute]

  subgraph HA[Home Assistant]
    CF[config_flow.py<br/>setup / reconfigure / preview]
    SVC[generate_scene action]
    PIPE[scene.py run_pipeline]
    GEN[generator.py]
    COORD[statnett.py coordinator]
    SENS[sensor.py<br/>18 sensors]
    FILES[(www/energy_scene<br/>scene.json + images)]
    SRC[(energy_scene_sources<br/>private photos)]
    RES[resource.py<br/>Lovelace resource]
  end

  subgraph Browser
    CARD[energy-scene-card.js]
    LAY[layout.js autoLayout]
    AMB[ambient.js]
  end

  CF --> PIPE
  SVC --> PIPE
  PIPE --> GEN
  GEN --> MAPS
  GEN --> GEM
  GEN --> OAI
  GEN --> FLASH
  PIPE --> FILES
  PIPE --> SRC
  STN --> COORD --> SENS
  FILES -- /energy_scene_files --> CARD
  SENS -- websocket states --> CARD
  RES -- /energy_scene_static --> CARD
  CARD --> LAY
  CARD --> AMB
```

## Backend modules

| File | Responsibility | HA imports? |
|---|---|---|
| `__init__.py` | `async_setup`: static paths, card resource. `async_setup_entry`: grid coordinator, sensor platform, `generate_scene` action, `_sync_manifest` | yes |
| `config_flow.py` | Five-step flow: `user` → `location` → `entities` → `generate` (progress task) → `preview`, plus `failed`. Reconfigure reuses the same steps | yes |
| `scene.py` | `run_pipeline` (photos → day → clean-up → dusk/night + detection), `save_candidate`, `write_manifest`, `discard_candidate`, `read_manifest` | **no** |
| `generator.py` | HTTP calls: geocoding, Maps/Street View fetch, Gemini and OpenAI image generation, Gemini detection, `normalise_features`, readable error messages | **no** |
| `const.py` | Keys, defaults, all prompts (`STYLE_PROMPT`, `DEFAULT_PROMPT`, `CLEAN_PROMPT`, `VARIANT_PROMPTS`, `DETECT_PROMPT`), paths | no |
| `svk.py` | Statnett URLs and pure parsers: `parse_overview`, `parse_flows`, `summarise` | **no** |
| `statnett.py` | `SwedenGridCoordinator` (DataUpdateCoordinator, 1 min) | yes |
| `sensor.py` | `GridSensor` (totals, shares) and `ExchangeSensor` (per country, `links` attribute) on device *Sveriges elsystem* | yes |
| `files.py` | Registers `/energy_scene_files` once. Called from setup **and** from the config flow, because during the first flow `async_setup` has not run yet | yes |
| `resource.py` | Adds/updates the card in Lovelace storage-mode resources (`?v=<version>`), removes duplicates, falls back to `add_extra_js_url` in YAML mode | yes |

The modules marked **no** are kept free of Home Assistant imports so that `scripts/` and
`tests/test_pure.py` can use them with only `aiohttp` installed.

## The drawing pipeline

```mermaid
sequenceDiagram
  participant F as config_flow / action
  participant P as scene.run_pipeline
  participant G as Google Maps
  participant I as Image model
  participant D as Gemini Flash
  F->>P: keys, lat/lon or address, heading, extra wishes
  P->>G: geocode (if address)
  P->>G: satellite z20 + z18 (640x640 @2x)
  P->>G: Street View metadata (80 m radius), photo towards the house
  P->>I: DEFAULT_PROMPT + photos → day image (2K)
  P->>I: CLEAN_PROMPT → day image without blades and smoke
  par
    P->>I: VARIANT_PROMPTS.dusk → dusk
    P->>I: VARIANT_PROMPTS.night → night
    P->>D: DETECT_PROMPT on day → features JSON
  end
  P-->>F: SceneResult(images, features, photos, warnings)
  F->>F: save_candidate (unique stem), preview
  F->>F: accept → write_manifest (activates, deletes old stems)
```

Failure handling is deliberately soft after the first image:

- The **day** image failing raises `SceneError` and ends on the *failed* step.
- **Clean-up** failing keeps the original day image and sets `features.static_parts = true`, so
  the card does not draw rotors and smoke on top of painted ones.
- **Dusk, night or detection** failing adds a warning. The card fakes missing variants with CSS
  filters and falls back to default positions for missing features.

The Street View heading defaults to the bearing from the panorama to the house (`_bearing`).

### Candidates and activation

`save_candidate` writes images under a fresh stem `scene-<unix><4 hex>` and returns a manifest
without activating it. The preview shows the candidate's URLs. On **accept**, `write_manifest`
atomically replaces `scene.json` (tmp file + `os.replace`) and deletes files of other stems. On
**redraw** or **change location**, `discard_candidate` deletes the candidate's files. The active
scene is therefore never touched until the user accepts.

Source photos go to the private `/config/energy_scene_sources/` (not served). The manifest holds no
coordinates. `write_manifest` also migrates files from older versions out of the public folder.

## `scene.json`

```jsonc
{
  "version": 1,
  "generated": 1797605024,
  "stem": "scene-1797605024ab12",
  "images": { "day": "/energy_scene_files/scene-...-day.jpg", "dusk": "...", "night": "..." },
  "features": {
    "house": [34.5, 61.4],                 // [x %, y %] of the image
    "roof_solar": [40.3, 53.8], "garage_solar": [..], "grid_entry": [..], "house_feed": [..],
    "car": [..], "charger": [..], "battery": [..],
    "edge_left": [0.0, 30.3], "edge_right": [99.9, 21.7],
    "hydro": [..], "nuclear": [..], "heat_plant": [..], "solar_farm": [..], "wind_farm": [..],
    "windows": [[x, y], ...], "chimneys": [[x, y], ...], "pylons": [[x, y], ...],
    "turbines": [{ "hub": [x, y], "base": [x, y], "r": 4.2 }, ...],   // r = rotor radius, % of height
    "waterfalls": [[x1, y1, x2, y2], ...],
    "water": [[[x, y], ...], ...],         // polygons
    "static_parts": true                   // only if clean-up failed
  },
  "warnings": ["night: Gemini HTTP 500: ..."],
  "entities": { "solar_power": "sensor.solar", "grid_power": "sensor.grid", ... },   // from the config entry
  "grid": { "production": "sensor.sveriges_elsystem_production", "exchange_no": "...", ... }
}
```

- The detection model returns `[y, x]` normalised to 0 to 1000 (Gemini's native box format).
  `normalise_features` converts to `[x, y]` percent and validates shapes.
- `entities` and `grid` are written by `_sync_manifest` on every entry setup, so changing sensors
  in Reconfigure does not need a redraw. `grid` maps each sensor's `translation_key` to its
  entity id, so renamed entities keep working.

## Sweden's grid data

`svk.py` calls two Statnett endpoints:

- `ProductionConsumption/GetLatestDetailedOverview`: per-country columns. `parse_overview`
  picks the `SE` column (production, consumption, nuclear, hydro, wind, thermal, not specified).
- `PhysicalFlowMap/GetFlow`: one row per link between bidding zones. `parse_flows` keeps links
  with exactly one Swedish end and aggregates them per neighbour country.
  **Sign convention: positive = export from Sweden.**

Every value carries a `measured_at` attribute (ISO UTC). Flows are per minute, the production
overview is published per 15 minutes about 30 minutes late, so the two clocks differ.

`summarise` adds import, export, net_export, wind_share and fossil_free_share (nuclear + hydro +
wind, capped at 100 %). Svenska kraftnät's own Kontrollrummet API is not public; Statnett
publishes the same Nordic operational data openly.

## Frontend modules

| File | Responsibility |
|---|---|
| `energy-scene-card.js` | Custom element. Loads the manifest, `_compose()` merges manifest + card config (`entities`, `grid`, `node_overrides`, `extra_*`, `nodes`/`flows`), builds DOM + SVG, updates values on every `hass` change, leader lines, flows, edit mode |
| `layout.js` | `autoLayout(manifest, lang, has)` → `{nodes, flows}`. A greedy `Placer` puts boxes around their anchors while avoiding reserved corners and each other. `resolveRef` turns `"pylons.2"` into coordinates. Labels in Swedish and English, flags, colours |
| `ambient.js` | `Ambient.build()` creates water glints (clipped to water polygons), waterfall streaks, window glows, smoke puffs, turbine rotors, clouds and precipitation. `Ambient.update(hass)` sets CSS variables (`--night`, `--dusk`, `--overcast`, `--rotor`, `--drift`) from the sun, weather and wind |

Design choices:

- **No build step, no dependencies.** The card is three ES modules served as static files. Cache
  busting is done with `?v=<version>` on the resource URL and on the internal imports.
- **Coordinates in percent** of the image. The SVG uses a 1000-wide viewBox with the height from
  the image aspect ratio. Boxes are absolutely positioned HTML. A ResizeObserver recomputes
  leader lines.
- **Animation in CSS.** JS only changes CSS variables and classes when values change (flows
  are quantised to 10 levels), so steady state costs almost nothing.
- **Units.** All power is converted to watts using `unit_of_measurement` (W, kW, MW, GW). Flow
  `max` and `threshold` are in watts.

## HTTP paths

| Path | Served from | Auth |
|---|---|---|
| `/energy_scene_static/*` | `custom_components/energy_scene/frontend/` | none (static) |
| `/energy_scene_files/*` | `/config/www/energy_scene/` | none (static) |
| `/local/energy_scene/*` | same folder, Home Assistant's standard `/local` | none |

The integration registers `/energy_scene_files` itself because `/local` only exists if `www/`
existed when Home Assistant started.

## Versioning

The version lives in four places that must match: `manifest.json`, `VERSION` in `__init__.py`,
`VERSION` plus both import query strings in `energy-scene-card.js`. Tags are `vX.Y.Z`. See
[development.md](development.md#releasing).
