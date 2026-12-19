# Energy Scene for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-41BDF5.svg)](https://hacs.xyz/docs/faq/custom_repositories/)
[![Validate](https://github.com/hkhard/ha-energy-scene/actions/workflows/validate.yml/badge.svg)](https://github.com/hkhard/ha-energy-scene/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/hkhard/ha-energy-scene)](https://github.com/hkhard/ha-energy-scene/releases)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

![Energy Scene: an illustrated house with live energy flows, the national power system and cross-border exchange](docs/demo.gif)

**Energy Scene** turns satellite and Street View photos of *your own house* into a polished
illustrated diorama, then brings it to life on your dashboard. You get live info boxes, animated
energy flows, a sky that follows the sun from day through dusk to night, real weather (clouds, rain
and snow), spinning wind turbines, smoking chimneys and glittering water. It also shows **your
country's power system**, with import and export on every interconnector to its neighbours.
28 European countries are supported.

- **One-click scene generation** during setup. It runs Google Maps photos through Gemini (or
  OpenAI) to draw day, dusk and night versions. You see a preview and can accept the result, redraw
  it or move the pin.
- **Zero-config Lovelace card**: `type: custom:energy-scene-card`. Boxes, leader lines and flows are
  placed automatically from features the AI found in the picture (roof panels, car, charger, pylons,
  turbines, water and more).
- **Live grid data**, free and without keys, from the best source per country:
  - **Sweden, Norway, Finland, Denmark, Estonia, Latvia, Lithuania:** Statnett's Nordic
    *driftsdata* feed, the same feed that Svenska kraftnät's Kontrollrummet map uses. Flows update
    every minute.
  - **France:** RTE eCO2mix, every 15 minutes.
  - **Germany, Netherlands, Belgium, Austria, Switzerland, Czechia, Poland, Italy, Spain, Portugal,
    Ireland, Great Britain** and 8 more: Energy-Charts (Fraunhofer ISE, ENTSO-E data), 1 to 5 hours
    behind real time.
- **23 languages**, following your Home Assistant language: setup, sensors, the card and country
  names in Bulgarian, Croatian, Czech, Danish, Dutch, English, Estonian, Finnish, French, German, Greek, Hungarian, Italian, Latvian, Lithuanian, Norwegian (Bokmål), Polish, Portuguese, Romanian, Slovak, Slovenian, Spanish and Swedish.

## Quick start

1. **Get API keys.** You need a Google Maps key (Maps Static, Street View Static, Geocoding) and a
   Gemini key from [AI Studio](https://aistudio.google.com/apikey). See [API keys](docs/user/02-api-keys.md).
<!-- ha-marketplace:exclude-start -->
2. **Install.** In Home Assistant 2026.11 or later, open **Settings → Marketplace** (on older
   versions, HACS). Search for **Energy Scene**, or add `https://github.com/hkhard/ha-energy-scene`
   under **⋮ → Custom repositories** as type **Integration**. Then download it.

   [![Open in the Marketplace](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=hkhard&repository=ha-energy-scene&category=integration)

   Neither? See the install script in [Installation](docs/user/03-installation.md).
<!-- ha-marketplace:exclude-end -->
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
| | [5. The dashboard card](docs/user/05-card.md) · [6. Your country's power system](docs/user/06-power-system.md) · [7. Animation and weather](docs/user/07-animation.md) · [8. Customising the layout](docs/user/08-customising.md) |
| | [9. Redrawing and automations](docs/user/09-redraw-automation.md) · [10. Troubleshooting](docs/user/10-troubleshooting.md) · [11. FAQ, privacy and uninstall](docs/user/11-faq.md) |
| **Developers** | [Architecture](docs/architecture.md) · [Developing](docs/development.md) |
| **AI coding agents** | [AGENTS.md](AGENTS.md) |

## Try it without Home Assistant

```bash
python3 -m http.server 8000                       # from the repo root
open http://localhost:8000/examples/demo.html     # controls for sun, weather, wind and grid
```

## Status

Version **0.5.2**. Installs from the Home Assistant Marketplace (or HACS before 2026.11) or with the
install script. The request to list it in the default catalog is
[pending](https://github.com/hacs/default/pull/16714). Until then, add it as a custom repository. Requires Home
Assistant 2024.11 or newer. Grid data covers 28 European countries (see
[chapter 6](docs/user/06-power-system.md)). The scene itself works anywhere Google Maps has imagery.
