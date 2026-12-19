# 4. Setting up your scene

Go to **Settings → Devices & services → Add integration → Energy Scene**. Setup has five screens.

## Step 1: API keys

| Field | What to enter |
|---|---|
| **Google Maps API key** | Key 1 from [chapter 2](02-api-keys.md) |
| **Image generator** | *Google Gemini* (recommended), *OpenAI*, or *None (photos only)* |
| **Image generator API key** | Your Gemini key. Leave it blank only if the Maps key also has the Generative Language API enabled |
| **Model** | Leave blank. Advanced users can enter another Gemini image model name |

*None (photos only)* skips drawing completely. Use it if you want to supply your own picture
with the card's `image:` option ([chapter 8](08-customising.md)).

## Step 2: Your house

| Field | What to enter |
|---|---|
| **House location** | Drag the pin onto **your roof**. It starts at your Home Assistant home location. Zoom in on the map to be precise. The satellite photo is centred here |
| **Address** (optional) | If filled in, the address is looked up and **overrides the pin** |
| **Street View direction** (optional) | Leave blank: the camera automatically points from the nearest Street View spot towards your house. Enter degrees (0 = north, 90 = east) if it picks the wrong side |
| **Extra wishes for the drawing** | Free text, for example `summer, green lawn`, `red barn to the left of the house`, `no snow`, `show the lake behind the house` |
| **Power system to show** | A country: creates its grid sensors and draws its interconnectors in the picture. It starts at your Home Assistant country. **None** leaves the grid out ([chapter 6](06-power-system.md)) |

Tips for a good drawing:

- Put the pin on the **main house**, not the middle of the plot.
- If there is no Street View near you, the drawing is based on the satellite photo only. Use the
  extra wishes to describe facade colour, roof type and so on.
- Wishes are written in English or Swedish, and short phrases work best.

## Step 3: What should be shown on the house

All fields are optional. Pick the sensors you have. Each one becomes a box and an animated flow
in the picture.

| Field | Expected sensor | Sign convention |
|---|---|---|
| Solar power | W or kW | Production, positive |
| Grid power | W or kW | **+ import, − export** |
| Battery power | W or kW | **+ charging, − discharging** |
| Battery level | % | |
| EV charging power | W or kW | |
| House consumption | W or kW | |
| Spot price | SEK/kWh, öre/kWh or similar | Shown as a panel in the top right |
| Outdoor temperature | A temperature sensor **or** a `weather.*` entity | Panel in the top right. A weather entity also drives clouds and snow |
| Local wind speed | m/s or km/h | Spins the turbines at a realistic speed |

> If your grid sensor uses the opposite sign (+ export), choose it anyway and flip it later with
> `invert: true` on the flow ([chapter 8](08-customising.md)).

To change only the sensors later, click **Configure** on the entry, or **Reconfigure** →
**Change devices (keep the pictures)**. The pictures are kept and nothing is drawn.

When you run **Reconfigure** → **Change everything** and a scene already exists, there is an
extra tick box, **Draw a new scene**. Leave it off to keep the pictures. Tick it to make a new
drawing.

## Step 4: Drawing (1 to 3 minutes)

A progress screen is shown while the integration:

1. Downloads two **satellite** photos (close up and wider) and a **Street View** photo.
2. Asks the image model to draw a polished **day** illustration of the house and the surroundings.
3. Makes a second pass that **removes wind turbine blades and chimney smoke**, because the card
   animates those itself.
4. Relights the same picture to **dusk** and **night** (same composition, lit windows at night).
5. **Finds features** in the picture: house, solar roof, car, charger, windows, chimneys, wind
   turbines, pylons, water, waterfalls, power plants, and where the power lines leave the picture.

Keep the dialog open until the preview appears.

## Step 5: Preview

You see the three images, the list of features found (for example `windows (10), turbines (13)`)
and any warnings.

| Choice | What happens |
|---|---|
| **Use this scene** | Saves it and finishes setup. The previous scene (if any) is deleted |
| **Draw again** | Discards this drawing and makes a new one. You can change **Extra wishes** first |
| **Change location** | Back to step 2 to move the pin or change the address |

Each *Draw again* is a new paid drawing (about USD 0.50, see [chapter 1](01-requirements.md)).

### If drawing fails

You get a **Drawing failed** screen with the error text and two choices: **Try again** or
**Edit settings** (back to step 1). Common errors and fixes are in
[chapter 10](10-troubleshooting.md).

## What you have now

- A device for the power system, for example **Sveriges elsystem** with 18 sensors, if you
  picked a country.
- The scene files in `/config/www/energy_scene/` (`scene.json` plus images).
- The card resource registered automatically.

Next: [5. The dashboard card](05-card.md)
