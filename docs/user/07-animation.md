# 7. Animation and weather

The picture is alive. Everything below works automatically. This chapter explains what drives
each effect and how to adjust it.

| Effect | Driven by | Default source |
|---|---|---|
| Day → dusk → night crossfade | Sun elevation | `sun.sun` |
| Warm glowing windows at night | Sun elevation | `sun.sun` |
| Clouds and a greyer, flatter light | Weather condition, optionally your solar production | First `weather.*` entity, or the one you picked as outdoor temperature |
| Snow or rain | Weather condition (`snowy`, `rainy`, `pouring`, `hail` and so on) | Same weather entity |
| Wind turbine rotor speed | Local wind speed, otherwise your country's wind production | Wind sensor from setup, otherwise the *Wind power* sensor |
| Chimney smoke drift | Same as the turbines | |
| Glinting water, falling water at the dam | Always on | |

Turbine blades and smoke are drawn live by the card on top of the picture, which is why the
drawing step removes them from the image.

## Adjusting it

Add an `ambient:` section to the card:

```yaml
type: custom:energy-scene-card
ambient:
  sun_entity: sun.sun
  weather_entity: weather.forecast_home
  wind_entity: sensor.wind_speed      # m/s or km/h, or a power sensor in MW/GW
  light_entity: sensor.solar_power    # optional: detects overcast from low solar output
  light_max: 10000                    # your solar peak in W, used with light_entity
  smoke: true
  turbines: true
  water: true
```

| Option | Default | Meaning |
|---|---|---|
| `sun_entity` | `sun.sun` | Entity with an `elevation` attribute |
| `weather_entity` | auto | Weather entity for clouds, rain and snow. `null` disables weather |
| `wind_entity` | auto | Local wind speed (m/s, km/h) or a power sensor (W to GW). A power sensor is compared with `wind_max` |
| `wind_max` | your country's installed wind (Sweden 17000, Germany 75000, ...) | MW that counts as full speed when `wind_entity` is a power sensor. Without a known country: 16000 |
| `rpm` | live | Fixed rotor speed. Without any wind data the rotors turn at 9 rpm |
| `speedup` | `1` | Multiply the rotor speed for a livelier picture |
| `rotor_squash` | `0.92` | Horizontal squash of the rotors to match the drawing's perspective |
| `light_entity` | none | Solar power sensor. When the sun is up but production is much lower than `light_max × sin(elevation)`, the scene gets cloudier |
| `light_max` | `1000` | Expected peak of `light_entity` in its own unit |
| `smoke` | `true` | Chimney smoke on or off |
| `turbines` | `true` | Rotors on or off |
| `water` | `true` | Water glints and waterfall on or off |

Turn everything off with:

```yaml
ambient: false
```

## Testing the look

Fixed values override the live data, which is handy for checking how the night or a snowstorm
looks:

```yaml
ambient:
  elevation: -10        # sun 10° below the horizon = night
  overcast: 0.7         # 0 = clear, 1 = fully overcast
  precipitation: snow   # snow or rain ("" for none)
  rpm: 15               # turbine speed
```

Remove them again when you are done. You can also open `examples/demo.html` from the repo in a
browser, which has controls for the sun, weather and wind (see the main README).

## No dusk or night image?

If one of the relit versions failed during drawing, the preview shows a warning such as
`night: ...`. The card then darkens or warms the day image with filters instead. Redraw with
**Reconfigure** to get all three.

Next: [8. Customising the layout](08-customising.md)
