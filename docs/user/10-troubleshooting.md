# 10. Troubleshooting

## Drawing fails during setup

The **Drawing failed** screen shows the error. Choose **Edit settings** to fix keys, or
**Try again**.

| Error contains | Cause | Fix |
|---|---|---|
| `Gemini refused the API key (403)` / `PERMISSION_DENIED` | The key used for Gemini cannot call the Gemini API. Usually the image key was left blank, so the Maps key was used | Create a key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey) and enter it as **Image generator API key**. Or enable *Generative Language API* on the Maps key ([chapter 2](02-api-keys.md#option-b-one-key-for-everything)) |
| `Gemini quota exceeded (429)` | Billing is not enabled, or you hit a rate limit | Enable billing on the Gemini key's project. Wait a minute and try again |
| `The Gemini API key is not valid` | Typo, or the key was deleted | Copy the key again |
| `REQUEST_DENIED` or `This API project is not authorized` from Maps | An API is not enabled on the Maps key | Enable Maps Static, Street View Static and Geocoding ([chapter 2](02-api-keys.md)) |
| `A Google Maps API key is needed` | Maps key field empty | Enter it in step 1 |
| `ZERO_RESULTS` / geocoding error | The address could not be found | Clear the address and use the pin instead |
| `ClientConnectorError` / `TimeoutError` | No internet from Home Assistant, or DNS issues | Check that HA can reach `googleapis.com` |
| `OpenAI HTTP 400` | Wrong model or organisation not verified for image models | Leave Model blank, check your OpenAI account |

More detail is in the log: **Settings → System → Logs**, search for `energy_scene`.

## The preview shows question marks instead of images

You are on version 0.3.0, where the image address was not ready during the very first setup.
Choose **Use this scene** (the images are saved fine), then update ([chapter 3](03-installation.md#updating)).
From 0.3.1 the preview works on a fresh install too.

## "Custom element not found: energy-scene-card"

1. **Reload the browser** with Cmd+Shift+R or Ctrl+Shift+R. In the companion app:
   Settings → Companion app → Debugging → **Reset frontend cache**, then restart the app.
2. Check **Settings → Dashboards → ⋮ → Resources**. There should be
   `/energy_scene_static/energy-scene-card.js?v=...` of type *JavaScript module*. The integration
   adds it at startup. If it is missing, add it by hand with exactly that URL (without `?v=`
   is fine).
3. Open `https://<your-ha>/energy_scene_static/energy-scene-card.js` in the browser. You should
   see JavaScript. A 404 means the integration is not loaded. Check that it is listed under
   Settings → Devices & services and look in the log.

## The card is empty or says it cannot load the scene

- No scene has been accepted yet. Run **Reconfigure** and draw one.
- Open `https://<your-ha>/energy_scene_files/scene.json`. It should show JSON. If it is 404,
  restart Home Assistant.
- If you chose *None (photos only)*, there is no illustration. Set `image:` on the card.

## Boxes are missing

- A box only appears if its sensor exists and is chosen in setup (or under `entities:`).
- Solar, car and battery boxes also need the matching feature in the picture (`roof_solar`,
  `car`). Check the preview's *Found:* list. If something was not found, redraw, or add the box
  yourself with an explicit `anchor: [x, y]` ([chapter 8](08-customising.md)).
- On narrow screens (under 900 px wide) the energy mix pie and the power system panel are hidden on
  purpose.

## Boxes are in a bad place or overlap

Use `edit_mode: true`, drag the boxes and paste the printed `node_overrides` into the card
([chapter 8](08-customising.md#edit-mode-point-and-click)).

## Flows go the wrong way

Your sensor uses the opposite sign convention. Override the flow with `invert: true`, or use
your own `flows:`. The integration expects **grid + import / − export** and **battery + charge /
− discharge**.

## Turbines are not spinning / spin in the wrong place

- No rotors appear if the drawing's clean-up step failed. Look for a `cleanup:` warning. The
  blades are then part of the image and the card does not draw a second set.
- Rotors stop when the wind is below 2.5 m/s. That is intentional.
- If the hubs are slightly off, redraw. Feature detection usually improves with a new drawing.

## No clouds, rain or snow

The card uses the first `weather.*` entity it finds. Set `ambient: {weather_entity: weather.xxx}`
to pick the right one. Check that its state is a standard condition such as `cloudy`, `rainy` or
`snowy`.

## Grid sensors are unavailable

- The source may be briefly down. The sensors keep their last values and recover on the next
  poll. Only right after a restart do they show *unavailable* until the first answer.
- Check that Home Assistant can reach your country's source: `driftsdata.statnett.no`,
  `odre.opendatasoft.com` (France) or `api.energy-charts.info` (other countries).
- Energy-Charts answers *429 Too Many Requests* if it is asked too often, for example by several
  Home Assistant installations behind one IP address. The integration then waits for the next
  poll.

## The grid numbers look old

They are as fresh as the source. Germany and most other Energy-Charts countries are 1 to 5 hours
behind real time. See the table in [chapter 6](06-power-system.md#countries-and-sources). The
time next to the clock icon in the power system panel tells you how old they are.

## The house looks wrong

- Move the pin exactly onto the roof and redraw.
- Set **Street View direction** if the photo shows the neighbour's house.
- Describe what is wrong in **Extra wishes**: "white house with black roof", "the garage is on
  the left", "no pool".

## Getting help

Collect:

1. The version: **Settings → Devices & services → Energy Scene** (or the Marketplace), or
   `git -C /config/energy-scene-src describe --tags` with the script install
2. The log lines containing `energy_scene`
3. Your card YAML
4. A screenshot

Then open an [issue on GitHub](https://github.com/hkhard/ha-energy-scene/issues). Do not post
your API keys, and crop your address out of screenshots.

Next: [11. FAQ, privacy and uninstall](11-faq.md)
