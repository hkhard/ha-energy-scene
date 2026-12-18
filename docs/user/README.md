# Energy Scene user guide

![Energy Scene](../demo.gif)

This guide takes you from nothing to a living picture of your house on your Home Assistant
dashboard. Follow the chapters in order the first time. After that, use them as reference.

| # | Chapter | What you will do |
|---|---|---|
| 1 | [Requirements and costs](01-requirements.md) | Check what you need and what it costs |
| 2 | [API keys](02-api-keys.md) | Create the Google Maps key and the Gemini key |
| 3 | [Installation and updates](03-installation.md) | Install the integration on your Home Assistant box, and later update it |
| 4 | [Setting up your scene](04-setup.md) | Add the integration, place your house, pick sensors, approve the drawing |
| 5 | [The dashboard card](05-card.md) | Put the scene on a dashboard |
| 6 | [Your country's power system](06-power-system.md) | Understand the grid sensors and the import/export arrows |
| 7 | [Animation and weather](07-animation.md) | Day and night, clouds, snow, turbines and smoke |
| 8 | [Customising the layout](08-customising.md) | Add your own boxes and flows, full option reference |
| 9 | [Redrawing and automations](09-redraw-automation.md) | Make a new drawing, for example a summer version |
| 10 | [Troubleshooting](10-troubleshooting.md) | Error messages and how to fix them |
| 11 | [FAQ, privacy and uninstall](11-faq.md) | What is sent where, removing everything |

## The short version

1. Create a **Google Maps API key** and a **Gemini API key** ([chapter 2](02-api-keys.md)).
2. Install from the **Marketplace** (HACS on older versions) or with the **install script** ([chapter 3](03-installation.md)).
3. Go to **Settings → Devices & services → Add integration → Energy Scene** and follow the
   steps ([chapter 4](04-setup.md)).
4. Add a card with `type: custom:energy-scene-card` ([chapter 5](05-card.md)).

## Words used in this guide

| Word | Meaning |
|---|---|
| **Scene** | The set of three illustrations of your house (day, dusk, night) plus the list of things found in them |
| **Feature** | Something the AI located in the picture, such as the roof panels, the car, a pylon or a wind turbine |
| **Box / node** | An info label on the picture, for example "Solar 3.2 kW" |
| **Flow** | An animated line of moving dots that shows power going from one place to another |
| **Interconnector** | A power cable between your country and a neighbouring country |
| **Reconfigure** | The menu item on the integration that runs the setup steps again |
