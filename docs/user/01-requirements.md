# 1. Requirements and costs

## You need

| What | Why | Notes |
|---|---|---|
| Home Assistant **2024.11 or newer** | Runs the integration and the card | Home Assistant OS or Supervised make installation easiest, because they have the Terminal add-on |
| **Terminal & SSH** add-on (or *Advanced SSH & Web Terminal*) | To install and update | Settings → Add-ons → Add-on store |
| Access to the GitHub repo `hkhard/ha-energy-scene` | The repo is private | You add a *deploy key* for your Home Assistant box, see [chapter 3](03-installation.md) |
| A **Google Cloud API key** | Satellite photo, Street View photo, address lookup | Maps Static API, Street View Static API, Geocoding API |
| A **Gemini API key** (recommended) or an OpenAI key | Draws the illustration and finds features in it | Gemini is also needed for feature detection, see below |
| A browser that supports modern JavaScript | Shows the card | Any current Chrome, Safari, Firefox or Edge, plus the Home Assistant apps |

Optional, but they make the picture richer:

- Power sensors for **solar**, **grid** (+ import, − export), **battery** (power and level),
  **EV charging** and **house consumption**.
- A **spot price** sensor (for example from Nordpool).
- An **outdoor temperature** sensor or a **weather** entity.
- A local **wind speed** sensor (makes the turbines spin at the real speed).

## Gemini or OpenAI?

| | Gemini (default) | OpenAI |
|---|---|---|
| Draws day, dusk and night | Yes (`gemini-3-pro-image`, 2K) | Yes (`gpt-image-1`) |
| Finds roof, car, turbines and more (feature detection) | Yes | No. Without a Gemini key the card shows the picture without automatic positions |
| Can reuse the Google Maps key | Yes, if the Generative Language API is enabled for it | No |

Use Gemini unless you have a reason not to.

## What it costs

Grid data (Statnett, RTE, Energy-Charts) is free and needs no key. The two Google services are billed per request:

| Service | Calls per drawing | Typical cost |
|---|---|---|
| Maps Static (satellite, 2 zoom levels) | 2 | Covered by Google Maps Platform's monthly free usage for a home user |
| Street View Static (metadata + photo) | 2 | Same as above |
| Geocoding (only if you type an address) | 1 | Same as above |
| Gemini image generation | 4 images (drawing, clean-up, dusk, night) | Roughly USD 0.50 per complete drawing at the time of writing |
| Gemini feature detection (Flash) | 1 | Less than one US cent |

So **each drawing costs around half a dollar**, and nothing is charged while the card simply
shows the scene. The scene is only redrawn when you ask for it (Reconfigure or the
`energy_scene.generate_scene` action). Always check current prices on Google's
[Gemini API pricing](https://ai.google.dev/pricing) and
[Maps pricing](https://mapsplatform.google.com/pricing/) pages.

> **Note:** Gemini's image models are not part of the free tier. The Gemini key must belong to a
> Google Cloud project with **billing enabled**, otherwise you get a "quota exceeded (429)" error.

## Network access

Home Assistant must be able to reach:

- `maps.googleapis.com` (photos and geocoding)
- `generativelanguage.googleapis.com` (Gemini) or `api.openai.com` (OpenAI)
- One grid data source, depending on the country you pick ([chapter 6](06-power-system.md)):
  `driftsdata.statnett.no` (Nordic and Baltic countries, every minute),
  `odre.opendatasoft.com` (France, every 5 minutes) or `api.energy-charts.info` (other countries,
  every 10 minutes)
- `github.com` (only for installing and updating)

Next: [2. API keys](02-api-keys.md)
