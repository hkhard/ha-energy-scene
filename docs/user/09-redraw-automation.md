# 9. Redrawing and automations

## Redraw from the user interface (with preview)

1. **Settings → Devices & services → Energy Scene**.
2. Click **⋮** on the entry → **Reconfigure** → **Change everything**.
3. Go through the steps. Your keys and settings are pre-filled. Change what you want, for example
   the extra wishes, the pin or the Street View direction.
4. In step 3, tick **Draw a new scene**.
5. Wait for the preview and choose **Use this scene**, **Draw again** or **Change location**.

The old scene stays active until you choose *Use this scene*. If you cancel, nothing changes.

**Change devices only:** click **Configure** (the gear) on the entry, or **Reconfigure** →
**Change devices (keep the pictures)**. You only see the sensor fields. Nothing is drawn, so it is
free and instant, and open dashboards pick the new sensors up within a minute.

## Redraw with an action (no preview)

The action `energy_scene.generate_scene` makes a new drawing and **activates it directly**. It
uses the saved settings unless you pass others.

| Field | Meaning |
|---|---|
| `latitude`, `longitude` | Another position (defaults to the configured house) |
| `address` | Looked up and used instead of latitude/longitude |
| `heading` | Street View direction in degrees |
| `extra_prompt` | Extra wishes for this drawing only |

Values you pass are used for this drawing only. They are not saved as settings.

Try it in **Developer tools → Actions**:

```yaml
action: energy_scene.generate_scene
data:
  extra_prompt: "summer, green grass, no snow, flowers in the garden"
```

Tick **Return response** to see the result: the image URLs, the features found and any warnings.

## Automation examples

### A summer and a winter scene

Each run costs a drawing (about USD 0.50), so twice a year is cheap.

```yaml
alias: Energy Scene - summer look
triggers:
  - trigger: template
    value_template: "{{ now().month == 5 and now().day == 15 and now().hour == 3 }}"
actions:
  - action: energy_scene.generate_scene
    data:
      extra_prompt: "lush summer, green grass and trees, no snow, light evening sky"
---
alias: Energy Scene - winter look
triggers:
  - trigger: template
    value_template: "{{ now().month == 11 and now().day == 15 and now().hour == 3 }}"
actions:
  - action: energy_scene.generate_scene
    data:
      extra_prompt: "winter, snow on the ground and roofs, frosty trees"
```

### Notify when the drawing is done

```yaml
actions:
  - action: energy_scene.generate_scene
    data:
      extra_prompt: "autumn colours"
    response_variable: scene
  - action: notify.mobile_app_my_phone
    data:
      title: New Energy Scene
      message: >
        Found {{ scene.features | length }} feature types.
        {{ 'Warnings: ' ~ scene.warnings | join(', ') if scene.warnings else 'No warnings.' }}
```

### Use the grid sensors

```yaml
alias: Run the dishwasher on clean power
triggers:
  - trigger: numeric_state
    entity_id: sensor.sveriges_elsystem_fossil_free_share
    above: 97
conditions:
  - condition: time
    after: "09:00:00"
    before: "21:00:00"
actions:
  - action: switch.turn_on
    target:
      entity_id: switch.dishwasher
```

## Where the files are

`/config/www/energy_scene/`:

| File | What |
|---|---|
| `scene.json` | The active scene: image URLs, features, your sensor mapping |
| `scene-<id>-day.jpg`, `-dusk.jpg`, `-night.jpg` | The three illustrations |

The source photos (satellite and Street View) are kept privately in
`/config/energy_scene_sources/scene-<id>-src-*`.

When a new scene is activated, files from older scenes are deleted automatically. To keep a
favourite, copy its files somewhere else first. You can then point the card at them with
`images:` ([chapter 8](08-customising.md)).

Next: [10. Troubleshooting](10-troubleshooting.md)
