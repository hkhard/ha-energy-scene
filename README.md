# Energy Scene for Home Assistant

![Energy Scene demo](docs/screenshot.jpg)

A cartoon illustration of **your own house** (generated from Google Maps imagery) with
live info boxes and **animated energy flows** driven by your power sensors.

Two parts in one HACS integration:

1. **`energy_scene.generate_scene` service** – fetches satellite (zoom 20 + 18) and Street View
   images of your home (HA home location, lat/lon or an address), then asks an image model
   (Gemini `gemini-3-pro-image` at 2K, or OpenAI `gpt-image-1`) to redraw it as an isometric
   cartoon scene. Output: `/config/www/energy_scene/scene.jpg` (or `.png`, whatever the model returns) = `/local/energy_scene/scene.jpg`.
   Source photos are saved next to it.
2. **`custom:energy-scene-card`** – auto-loaded Lovelace card. Overlays info boxes and SVG flow
   paths on the image. Dots move along each path; speed and size scale with power, direction
   flips with the sign (e.g. grid import/export, battery charge/discharge), idle flows dim.

## Install
- HACS → Custom repositories → this repo (type *Integration*), install, restart.
- Settings → Devices & services → Add *Energy Scene*.
  - Google Cloud key with **Maps Static API**, **Street View Static API**, **Geocoding API**.
  - Image provider `gemini` (can reuse the same Google key if Gemini API is enabled), `openai`, or `none` (only fetch photos).

## Generate your scene
Developer tools → Actions:
```yaml
action: energy_scene.generate_scene
data:
  extra_prompt: Snowy winter, white EV in the driveway, wind turbines on the hills in the background
```
Re-run with different prompts until you like it (use `filename:` to keep variants). Without Home Assistant you can try the prompt with
`GEMINI_API_KEY=... uv run --with aiohttp scripts/gen_demo_scene.py out [photo.jpg ...]`. If Street View
looks at the wrong house, pass `heading:` (degrees).

## Lay out the card
See [`examples/dashboard.yaml`](examples/dashboard.yaml). Set `edit_mode: true`, then:
- **click** the image to draw a flow path → copy the `path:` list,
- **drag** boxes → their new `x`/`y` are listed for copy.

### Card options
| key | |
|---|---|
| `image` | scene URL (required) |
| `aspect_ratio` | default: taken from the image |
| `edit_mode` | layout helper: click = path point, drag = move box, shift+drag = move anchor |
| `nodes[]` | `id, style (box / panel / pie / stats), title, entity, unit, power_unit (W/kW/MW/GW), decimals, color, x, y` or `right, bottom`, `width, anchor: [x, y], leader: false, priority: low, tap_entity` |
| box extras | `subtitle`, `sub_entity, sub_prefix, sub_decimals, sub_unit`, `bar_max`, `share_of: [entities]` (shows "NN % subtitle" + bar), `rows[]: icon, name, entity, attribute, unit, decimals, color, value_color, negative_color` |
| `style: pie` | `segments[]: name, entity, color` |
| `style: stats` | `items[]: entity, label, color, power_unit, decimals`, `footer[]: icon, color, entity, prefix, suffix, text` |
| `flows[]` | `from, to` (node ids, uses their anchors), `path` (points in between), `entity, invert, max` (W at full speed), `threshold` (W), `style: powerline`, `color, dot_color, dots, dot_size, width, dashed, duration_min, duration_max` |

Power units W/kW/MW/GW are auto-scaled and numbers use your HA locale (decimal comma in Swedish).
Below 900 px card width the layout switches to compact: `pie`/`stats`/`priority: low` boxes hide, subtitles drop.

## Local demo
`python3 -m http.server` in the repo, open `/examples/demo.html` (add `#edit` for edit mode). Uses a mocked `hass` with live-changing values and the generated `examples/demo-scene.jpg`.
