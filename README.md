# Energy Scene for Home Assistant

![Energy Scene demo](docs/screenshot.jpg)

An illustrated scene of **your own house**, drawn from Google Maps imagery, with live info
boxes, animated energy flows and a scene that comes alive: day / dusk / night following the
sun, clouds, snow and rain from your weather entity, spinning wind turbines, smoking chimneys,
glinting water and falling water at the dam. Sweden's power system and the **import / export
on every interconnector** (Svenska kraftnät's "Kontrollrummet" data) are shown in the picture.

## What happens during setup

Settings → Devices & services → Add **Energy Scene**:

1. **API keys** – Google key (Maps Static, Street View Static, Geocoding) and the image
   generator (Gemini by default; it can reuse the Google key, or OpenAI).
2. **Your house** – a map pin (defaults to your HA home), optional address, extra wishes for the
   drawing ("summer", "red barn next to the house", ...), and whether to show Sweden's grid.
3. **What to show** – optional sensors: solar, grid (+import/−export), battery, EV, house,
   spot price, outdoor temperature (sensor or weather), local wind speed.
4. **Drawing** (1–3 min, with a progress screen):
   satellite + Street View photos → cartoon day scene (`gemini-3-pro-image`, 2K) →
   an edit that removes turbine blades and smoke (the card animates them) →
   relit **dusk** and **night** versions with the same composition →
   feature detection (roof panels, car, charger, windows, turbines, chimneys, water,
   waterfalls, pylons, where power lines leave the picture, plants).
5. **Preview** – all three images and what was found. *Use this scene*, *Draw again* (with new
   wishes) or *Change location*.

**Reconfigure** on the integration runs the same steps. Tick "Draw a new scene" to redraw, or
leave it off to just change sensors. The action `energy_scene.generate_scene` redraws from
automations too.

Output lives in `/config/www/energy_scene/`: `scene.json` plus the images. Old drafts are deleted.

## The card: zero config

```yaml
type: custom:energy-scene-card
```

The integration adds the card to Dashboards → Resources itself (and bumps `?v=` on updates), so
no manual resource is needed. Reload the browser once after installing. With YAML-mode
dashboards it injects the script on page load instead.

It reads `/energy_scene_files/scene.json` (served by the integration from `/config/www/energy_scene/`) and lays everything out automatically from the
detected features: boxes next to the solar roof, car, plants, flows from the pylon that feeds the
house, Norway's interconnector to the left edge, Finland / Denmark / Germany / Poland / Lithuania
to the right edge, energy mix pie and "Sveriges elsystem just nu" panel. Labels follow your HA
language (Swedish or English).

### Sweden's power system

With "Show Sweden's power system" on, the integration polls Statnett's Nordic *driftsdata* feed
every 2 minutes. That is the feed Svenska kraftnät's Kontrollrummet map uses. The integration
creates these sensors (MW) on the device *Sveriges elsystem*:

| sensor | meaning |
|---|---|
| production, consumption, hydro, wind, nuclear, thermal, other | national totals |
| import, export, net_export | sum over all interconnectors (+ = out of Sweden) |
| exchange_no / _fi / _dk / _de / _pl / _lt | net export per neighbour, attribute `links` per cable (SE3-NO1, SE4-LT, ...) |
| wind_share, fossil_free_share | % of production (fossil free counts nuclear + hydro + wind) |

In the picture every neighbour has a flag chip at the image edge with an arrow and MW.
**Green → means export, red ← means import.** Dots run along the power line in the direction
the power flows, and the line switches colour when the direction flips.

### Ambient animation

| what | driven by |
|---|---|
| day → dusk → night crossfade, window glow | `sun.sun` elevation |
| clouds, greyer light, snow / rain | `weather.*` state (auto-detected), optional `light_entity` |
| turbine speed, smoke drift | local wind speed (m/s or km/h) or Sweden's wind power |
| water glints, waterfall | always on |

Override anything under `ambient:`:

```yaml
ambient:
  sun_entity: sun.sun
  weather_entity: weather.forecast_home
  light_entity: sensor.solar_power   # compared with light_max * sin(sun elevation) -> overcast
  light_max: 10000
  wind_entity: sensor.wind_speed
  smoke: true
  turbines: true
  water: true
  # elevation: -5   rpm: 12   overcast: 0.6   precipitation: snow   (fixed values for testing)
```

`ambient: false` turns it all off.

### Manual layout

You can always add or replace things. Coordinates are % of the image. Anchors and path
points may also be **feature names** from scene.json: `car`, `roof_solar`, `charger`,
`house_feed`, `pylons.2`, `turbines.0`, `chimneys.1`, `edge_left`, ...

```yaml
type: custom:energy-scene-card
entities:            # override / add to the sensors chosen during setup
  battery_power: sensor.battery_power
extra_nodes:         # keep the automatic layout and add these
  - {id: heatpump, title: Värmepump, entity: sensor.heatpump_power, color: "#4dd0e1", x: 8, y: 30, anchor: house}
extra_flows:
  - {entity: sensor.heatpump_power, color: "#4dd0e1", path: [grid_entry, house], max: 3000}
```

Setting `nodes:` / `flows:` replaces the automatic layout completely. See
[`examples/dashboard.yaml`](examples/dashboard.yaml). `edit_mode: true` lets you click out paths,
drag boxes and shift+drag anchors, then copy the printed values.

| key | |
|---|---|
| `scene` | manifest URL (default `/energy_scene_files/scene.json`) |
| `image` / `images: {day, dusk, night}` | use your own picture(s) instead |
| `entities`, `grid` | override the entity mapping from scene.json |
| `nodes[]` | `id, style (box/panel/pie/stats/border), dock (top-right/bottom-right/...), title, entity, attribute, unit, power_unit, decimals, color, x, y` or `right, bottom`, `anchor, leader, anchor_dot, priority, tap_entity` |
| box extras | `subtitle, sub_entity, sub_prefix, sub_decimals, sub_unit, bar_max, share_of: [entities], rows[]` |
| `style: border` | `country: NO/FI/DK/DE/PL/LT` → flag chip, arrow and colour from the sign |
| `flows[]` | `from, to, path, entity, invert, max, threshold, style: powerline, color, colors: {positive, negative}, dots, dot_size, width, dashed` |

## Try it without Home Assistant

```bash
python3 -m http.server 8000          # repo root
open http://localhost:8000/examples/demo.html   # sliders for sun, weather, wind
```

The demo scene in `examples/scene/` was made with the real pipeline
(`scripts/gen_demo_scene.py`, Gemini key needed). `examples/svk-snapshot.json` is a real
Svenska kraftnät / Statnett snapshot. `scripts/redetect.py` re-runs only the feature detection.

## Tests

```bash
uv run --with pytest --with aiohttp pytest tests/test_pure.py
uv run --python 3.13 --with pytest-homeassistant-custom-component pytest tests/ha
```
