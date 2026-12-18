# 11. FAQ, privacy and uninstall

## FAQ

**Does it redraw the picture by itself?**
No. Drawing only happens in setup, Reconfigure (with *Draw a new scene* ticked) or when you call
`energy_scene.generate_scene`. The rest is live animation on top of a fixed image.

**Does it work outside Sweden?**
Yes. The scene, your house sensors and the animation work anywhere Google has satellite imagery.
The power system part covers 28 European countries ([chapter 6](06-power-system.md)). Elsewhere,
pick **None** in setup step 2.

**Can I use my own picture?**
Yes. Choose *None (photos only)* as the image generator, or keep the scene and set
`image: /local/my-house.jpg` (or `images: {day, dusk, night}`) on the card. Without feature
detection you position boxes yourself ([chapter 8](08-customising.md)).

**Why are the turbine blades and smoke not in the image?**
The drawing step removes them on purpose so the card can animate them. If they are still in the
image, the clean-up step failed (warning `cleanup:`) and the card does not add animated ones.

**How much data does the card use?**
The three images are loaded once (a few MB in total at 2K) and then cached by the browser. Live
values come through Home Assistant's normal websocket.

**Does it slow down my tablet?**
The animation uses CSS and SVG and runs smoothly on recent tablets. On very old devices use
`ambient: false`, or turn off parts of it (`smoke: false`, `water: false`).

**Can I have several houses?**
One Energy Scene entry per Home Assistant. For a second picture, generate it elsewhere and use
`images:` on a second card.

**Is it in the Marketplace or HACS?**
Yes, as a custom repository: `https://github.com/hkhard/ha-energy-scene`, type Integration.
The request to list it in the default catalog, so it shows up in search without the link, is
[pending](https://github.com/hacs/default/pull/16714). The HACS team reviews new entries
slowly, often over months.
See [chapter 3](03-installation.md).

## Privacy: what is sent where

| Data | Sent to | When |
|---|---|---|
| Your house coordinates (or address) | Google Maps Platform | Each drawing |
| Satellite and Street View photos of your house, your extra wishes | Google Gemini (or OpenAI) | Each drawing |
| The finished illustration | Google Gemini (feature detection) | Each drawing |
| Nothing about you | Your grid source: Statnett, RTE or Energy-Charts | Every 1 to 10 minutes (a plain public request) |
| Your sensor values | Nowhere | They stay in Home Assistant and your browser |

- API keys are stored in Home Assistant's config entry storage (`/config/.storage`), like every
  other integration's credentials. They are never sent to the browser or written to the scene
  files.
- The illustrations are stored in `/config/www/energy_scene/`. Anything there can be fetched by
  URL **without logging in** (this is how Home Assistant serves `/local`, and the integration's
  `/energy_scene_files/` path works the same way). Someone who knows your Home Assistant address
  and guesses the random file name could see the illustration. `scene.json` holds the feature
  positions and the entity IDs of your chosen sensors, but no sensor values and, from version
  0.3.2, no coordinates.
- The **source photos** of your house (satellite and Street View) are kept privately in
  `/config/energy_scene_sources/`, which is not served. Versions up to 0.3.1 stored them in the
  public folder; they are moved automatically after updating.
- Google's and OpenAI's API terms apply to the photos and prompts you send. See their privacy
  policies for how they handle API data.

## Uninstall

1. **Remove the card** from your dashboards.
2. **Settings → Devices & services → Energy Scene → ⋮ → Delete.** This removes the sensors.
3. Remove the resource: **Settings → Dashboards → ⋮ → Resources**, delete
   `/energy_scene_static/energy-scene-card.js`.
4. Remove the code.
   - **Marketplace or HACS:** open it, find **Energy Scene**, then **⋮ → Remove**.
   - **Script:** in the Terminal add-on run
     `rm /config/custom_components/energy_scene && rm -rf /config/energy-scene-src`.
5. Remove the pictures and source photos in the Terminal add-on, then restart Home Assistant:

   ```sh
   rm -rf /config/www/energy_scene /config/energy_scene_sources
   ha core restart
   ```

6. Optionally delete the API keys in the Google Cloud Console and AI Studio.

Back to the [user guide](README.md).
