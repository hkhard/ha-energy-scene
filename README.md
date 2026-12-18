# Energy Scene for Home Assistant

![Energy Scene: an illustrated house with live energy flows, Sweden's power system and cross-border exchange](docs/demo.gif)

**Energy Scene** turns satellite and Street View photos of *your own house* into a polished
illustrated diorama, then brings it to life on your dashboard. You get live info boxes, animated
energy flows, a sky that follows the sun from day through dusk to night, real weather (clouds, rain
and snow), spinning wind turbines, smoking chimneys and glittering water. It also shows **Sweden's
power system**, with import and export on every interconnector to Norway, Finland, Denmark, Germany,
Poland and Lithuania.

- **One-click scene generation** during setup. It runs Google Maps photos through Gemini (or
  OpenAI) to draw day, dusk and night versions. You see a preview and can accept the result, redraw
  it or move the pin.
- **Zero-config Lovelace card**: `type: custom:energy-scene-card`. Boxes, leader lines and flows are
  placed automatically from features the AI found in the picture (roof panels, car, charger, pylons,
  turbines, water and more).
- **Live grid data** from Statnett's Nordic *driftsdata* feed, the same feed that Svenska kraftnät's
  Kontrollrummet map uses. It updates every 2 minutes and adds 18 sensors.
- **Swedish and English** labels follow your Home Assistant language.

## Quick start

1. **Get API keys.** You need a Google Maps key (Maps Static, Street View Static, Geocoding) and a
   Gemini key from [AI Studio](https://aistudio.google.com/apikey). See [API keys](docs/user/02-api-keys.md).
2. **Install.** In the Home Assistant Terminal add-on, run `sh ha-install.sh` (see
   [Installation](docs/user/03-installation.md)). It sets up a read-only deploy key, clones this
   private repo and restarts Home Assistant.
3. **Add the integration.** Go to Settings → Devices & services → Add integration → **Energy Scene**.
   Enter the keys, place the pin on your house, pick your sensors and wait 1 to 3 minutes for the
   drawing. Then accept the preview.
4. **Add the card.** Edit a dashboard → Add card → Manual:

   ```yaml
   type: custom:energy-scene-card
   ```

   Reload the browser once. The integration registers the card resource for you.

## Documentation

| For | Document |
|---|---|
| **End users** | [User guide (start here)](docs/user/README.md) |
| | [1. Requirements and costs](docs/user/01-requirements.md) · [2. API keys](docs/user/02-api-keys.md) · [3. Installation and updates](docs/user/03-installation.md) · [4. Setting up your scene](docs/user/04-setup.md) |
| | [5. The dashboard card](docs/user/05-card.md) · [6. Sweden's power system](docs/user/06-sweden-grid.md) · [7. Animation and weather](docs/user/07-animation.md) · [8. Customising the layout](docs/user/08-customising.md) |
| | [9. Redrawing and automations](docs/user/09-redraw-automation.md) · [10. Troubleshooting](docs/user/10-troubleshooting.md) · [11. FAQ, privacy and uninstall](docs/user/11-faq.md) |
| **Developers** | [Architecture](docs/architecture.md) · [Developing](docs/development.md) |
| **AI coding agents** | [AGENTS.md](AGENTS.md) |

## Try it without Home Assistant

```bash
python3 -m http.server 8000                       # from the repo root
open http://localhost:8000/examples/demo.html     # controls for sun, weather, wind and grid
```

## Status

Version **0.3.2**. Private repository, installed with a deploy key (not HACS). Requires Home
Assistant 2024.11 or newer. Grid data covers Sweden only. The scene itself works anywhere
Google Maps has imagery.
