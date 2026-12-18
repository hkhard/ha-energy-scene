# Energy Scene for Home Assistant

A cartoon illustration of **your own house** (generated from Google Maps imagery) with
live info boxes and **animated energy flows** driven by your power sensors.

Two parts in one HACS integration:

1. **`energy_scene.generate_scene` service** – fetches satellite (zoom 20 + 18) and Street View
   images of your home (HA home location, lat/lon or an address), then asks an image model
   (Gemini `gemini-2.5-flash-image` or OpenAI `gpt-image-1`) to redraw it as an isometric
   cartoon scene. Output: `/config/www/energy_scene/scene.png` (= `/local/energy_scene/scene.png`).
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
Re-run with different prompts until you like it (use `filename:` to keep variants). If Street View
looks at the wrong house, pass `heading:` (degrees).

## Lay out the card
See [`examples/dashboard.yaml`](examples/dashboard.yaml). Set `edit_mode: true`, then:
- **click** the image to draw a flow path → copy the `path:` list,
- **drag** boxes → their new `x`/`y` are listed for copy.

### Card options
| key | |
|---|---|
| `image` | scene URL (required) |
| `aspect_ratio` | default: from image |
| `edit_mode` | layout helper |
| `nodes[]` | `id, title, entity, subtitle, unit, decimals, color, x, y, anchor_x, anchor_y, anchor: false, style: box\|panel, bar_max, tap_entity, rows[]` |
| `nodes[].rows[]` | `icon, name, entity, attribute, unit, decimals, color, value_color, negative_color` |
| `flows[]` | `from, to` (node ids), `path` (extra points), `entity, invert, max` (W at full speed), `threshold` (W), `color, dot_color, dots, dot_size, width, dashed, duration_min, duration_max` |

Units W/kW/MW/GW are auto-converted. Coordinates are percent of the image.

## Local demo
`python3 -m http.server` in the repo, open `/examples/demo.html` (add `#edit` for edit mode). Uses a mocked `hass`.
