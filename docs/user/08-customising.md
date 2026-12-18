# 8. Customising the layout

The automatic layout covers most homes. When you want more, there are three levels, from easy
to complete control:

1. **Tweak**: change sensors, move or hide automatic boxes (`entities`, `node_overrides`).
2. **Add**: keep the automatic layout and add your own boxes and flows (`extra_nodes`, `extra_flows`).
3. **Replace**: build the whole layout yourself (`nodes`, `flows`).

## Coordinates

All positions are **percent of the image**. `x: 0` is the left edge, `x: 100` the right edge,
`y: 0` the top and `y: 100` the bottom.

Instead of numbers, anchors and path points can use **feature names** that the AI found in your
picture. The full list is in `/config/www/energy_scene/scene.json` under `features`.

| Name | Is |
|---|---|
| `house` | Centre of the main house |
| `roof_solar`, `garage_solar` | Solar panels on the house or garage roof |
| `grid_entry` | Where the power cable reaches the house |
| `house_feed` | The pole or pylon feeding the house |
| `car`, `charger`, `battery` | EV, wall charger, home battery |
| `hydro`, `nuclear`, `heat_plant`, `solar_farm`, `wind_farm` | Power plants in the background |
| `edge_left`, `edge_right` | Where power lines leave the picture |
| `pylons.0`, `pylons.1`, ... | Each pylon, numbered |
| `turbines.0`, ... | Each wind turbine hub |
| `chimneys.0`, `windows.3`, ... | Each chimney or window |

## Level 1: tweak

### Different sensors than in setup

```yaml
type: custom:energy-scene-card
entities:
  battery_power: sensor.my_battery_power
  spot_price: sensor.nordpool_kwh_se3_sek_3_10_025
```

Keys: `solar_power`, `grid_power`, `battery_power`, `battery_soc`, `ev_power`, `house_power`,
`spot_price`, `outdoor_temperature`, `wind_speed`. Grid sensors can be overridden the same way
under `grid:` (keys `production`, `consumption`, `hydro`, `wind`, `solar`, `nuclear`, `fossil`,
`thermal`, `other`, `import`, `export`, `net_export`, `wind_share`, `fossil_free_share`, and
`exchange_` plus the lower-case country code, for example `exchange_no` or `exchange_debe`).
`grid_country: FR` changes the panel title, the flags and which neighbour goes on the left edge.

### Move or hide an automatic box

Every automatic box has an id:

| id | Box |
|---|---|
| `roof` | Solar |
| `car` | EV |
| `battery` | Battery |
| `home` | Home summary |
| `price`, `weather` | Top right panels |
| `se_wind`, `se_hydro`, `se_nuclear`, `se_other` | National production boxes. The prefix is your country code, for example `de_wind`, `fr_nuclear`, `fr_solar_nat`, `fr_fossil` |
| `b_no` (Norway on the left), `b_FI`, `b_DK`, `b_DE` ... | Country chips: `b_` plus the upper-case country code |
| `mix`, `system` | Energy mix pie, power system panel |

```yaml
type: custom:energy-scene-card
node_overrides:
  roof: {x: 28, y: 22}             # move the solar box
  battery: {title: Powerwall}      # rename
  se_nuclear: false                # hide
```

The easiest way to get the numbers is **edit mode** (below). Drag a box and it prints the
`node_overrides` lines for you.

## Level 2: add your own

```yaml
type: custom:energy-scene-card
extra_nodes:
  - id: heatpump
    title: Värmepump
    entity: sensor.heatpump_power
    color: "#4dd0e1"
    x: 6
    y: 30
    anchor: house
extra_flows:
  - entity: sensor.heatpump_power
    color: "#4dd0e1"
    path: [grid_entry, house]
    max: 3000
```

## Level 3: replace everything

Setting `nodes:` or `flows:` turns the automatic layout off completely. A full example is in
[`examples/dashboard.yaml`](../../examples/dashboard.yaml).

## Edit mode: point and click

```yaml
type: custom:energy-scene-card
edit_mode: true
```

A small panel appears on the card:

- **Click the image** to add path points. The panel shows `path: [[x, y], ...]` for a flow.
- **Drag a box** to move it. The panel shows `node_overrides:` lines.
- **Shift + drag a box** to move its anchor point (where the leader line points).
- **Copy** puts the text on the clipboard. **Clear path** starts over.

Paste the result into the card YAML and remove `edit_mode: true` when you are done. Clicking boxes
does not open more-info while edit mode is on.

## Option reference

### Card

| Option | Default | Meaning |
|---|---|---|
| `scene` | `/energy_scene_files/scene.json` | Scene manifest URL |
| `scene_refresh` | `60` | Seconds between checks for a changed `scene.json` (also checked when the tab becomes visible) |
| `image` | from scene | Use your own single picture instead |
| `images` | from scene | `{day: url, dusk: url, night: url}` your own pictures |
| `aspect_ratio` | from image | Width ÷ height |
| `entities` | from setup | Override house sensors (see above) |
| `grid` | from setup | Override grid sensors |
| `grid_country` | from setup | Country code of the grid sensors, for example `SE` or `DE` |
| `node_overrides` | none | `{id: {..fields..}}` to change, or `{id: false}` to hide, an automatic box |
| `extra_nodes`, `extra_flows` | none | Added to the automatic layout |
| `nodes`, `flows` | automatic | Replace the automatic layout |
| `ambient` | on | Animation settings, see [chapter 7](07-animation.md). `false` turns it off |
| `smooth` | `true` | Curved flow lines. `false` gives straight segments |
| `card_style` | | `flat` removes the card background, border, shadow and rounded corners |
| `edit_mode` | `false` | Point-and-click helper |

### Nodes (boxes)

| Field | Meaning |
|---|---|
| `id` | Name, used by `node_overrides` and by flows' `from` / `to` |
| `style` | `box` (default), `panel` (compact chip), `pie`, `stats`, `border` (country chip) |
| `title` | Heading text |
| `entity` | Sensor to show. Power units (W, kW, MW, GW) are scaled automatically |
| `attribute` | Show an attribute instead of the state (for example `temperature` on a weather entity) |
| `unit`, `decimals`, `power_unit` | Display unit, number of decimals, force `W` / `kW` / `MW` / `GW` |
| `color` | Accent colour, for example `"#ffca28"` |
| `x`, `y` | Top-left corner in %. Or `right`, `bottom` to measure from the right or bottom edge |
| `width` | Box width in % |
| `dock` | `top-right`, `top-left`, `bottom-right`, `bottom-left`. Stacks the box in that corner instead of `x`/`y` |
| `anchor` | Point the leader line goes to: `[x, y]` or a feature name |
| `leader` | `false` hides the leader line |
| `anchor_dot` | `false` hides the pulsing dot at the anchor |
| `priority` | `low` hides the box when the card is narrower than 900 px (pie and stats are low by default) |
| `tap_entity` | Entity opened on click (default: `entity`) |
| `subtitle` | Small text under the value |
| `sub_entity`, `sub_prefix`, `sub_unit`, `sub_decimals` | Second value under the main one |
| `bar_max` | Shows a bar, full at this value |
| `share_of` | List of entities. The box shows its share of their sum, with a bar |
| `attribute` + `time: true` | Show an ISO timestamp attribute as local clock time (used for `measured_at`) |
| `rows` | Lines with `icon`, `color`, `name`, `entity`, `decimals`, `value_color`, `negative_color` |
| `country` | For `style: border`: `NO`, `FI`, `DK`, `DE`, `PL` or `LT`. Positive value = export (green →), negative = import (red ←) |
| `segments` | For `style: pie`: list of `{name, entity, color}` |
| `items`, `footer` | For `style: stats`: big numbers `{entity, label, power_unit, decimals, color, negative_color}` and footer chips `{icon, color, entity, prefix, suffix, decimals, power_unit}` |

### Flows (animated lines)

| Field | Default | Meaning |
|---|---|---|
| `entity` | | Power sensor. **Positive = dots run along the path, negative = backwards** |
| `path` | | List of points: `[x, y]` or feature names |
| `from`, `to` | | Node ids. Their anchors are added at the start and end of the path |
| `invert` | `false` | Flip the sign (for sensors with the opposite convention) |
| `max` | `5000` | Watts at which the animation reaches full speed |
| `threshold` | `10` | Below this many watts the flow is idle (dimmed, no dots) |
| `color` | | Line and dot colour |
| `colors` | | `{positive: "#..", negative: "#.."}` colour by direction |
| `style` | | `powerline` for a thin high-voltage look |
| `dots`, `dot_size` | `3`, `4` | Number and size of the moving dots. `dots: 0` shows only the line |
| `width` | | Line width |
| `dashed` | `true` | `false` for a solid line |
| `duration_min`, `duration_max` | `1.4`, `7` | Seconds per lap at full and at minimum power |

Next: [9. Redrawing and automations](09-redraw-automation.md)
