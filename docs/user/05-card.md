# 5. The dashboard card

## Add the card

1. Open a dashboard and click **✏️ Edit dashboard** (top right).
2. **+ Add card** → scroll to the bottom → **Manual**.
3. Paste:

   ```yaml
   type: custom:energy-scene-card
   ```

4. **Save**.

That is all. The card loads your scene (`/energy_scene_files/scene.json`), the sensors you picked
during setup and the grid sensors of your country, and places everything automatically.

> **First time only:** reload the browser (Cmd+Shift+R / Ctrl+Shift+R) after installing. In the
> Home Assistant app, pull down to refresh or restart the app. The card resource is registered
> automatically, but an already open page does not know about it yet.

## Make it big

The scene looks best wide. Two good options:

- **A dedicated view.** Edit dashboard → **+** (add view) → set **View type** to **Panel (single
  card)**. Put the Energy Scene card in that view. It then fills the screen, which works well on
  a wall tablet.
- **Sections view.** Make the card full width: edit the card → **Layout** tab → drag the width to
  the maximum.

The card takes its shape from the image (usually 16:9). Force another shape with
`aspect_ratio: 1.6` (width divided by height).

## What you see

| In the picture | Meaning |
|---|---|
| **Box with a leader line** (Solar, Car, Battery) | Live value of your sensor. The dotted line points at the thing it describes |
| **Home box** | Summary: solar, buying/selling, house, battery level, charging |
| **Moving dots** | Power is flowing in that direction. More power means faster and bigger dots |
| **Grid line colour** | Red: buying from the grid. Green: selling to the grid |
| **Wind / Hydro / Nuclear / Solar / Fossil boxes** | Your country's production of that type, with its share of the total and a bar. A box only appears when the drawing has a matching wind farm, dam, nuclear plant, solar park or heating plant |
| **Flag chips at the edges** | Power exchange with each neighbour country (see [chapter 6](06-power-system.md)) |
| **Top right panels** | Spot price, and outdoor temperature (plus wind speed if configured) |
| **Energy mix pie** | Your country's production split right now |
| **Power system panel** (for example *Sveriges elsystem just nu*) | Production, consumption, net export, fossil-free share, wind share, total export and import, and the time of the production data |

The card updates live: values change as soon as Home Assistant gets a new state. If you change
sensors with **Reconfigure** or redraw the scene, open dashboards pick it up within a minute
without reloading.

**Click any box** to open the normal Home Assistant more-info dialog for that sensor, with history.

Boxes only appear for sensors that exist. If you did not pick a battery sensor, there is no battery
box.

## Language

Labels follow your Home Assistant user language. The setup steps, sensor names, card labels and
country names are translated into Bulgarian, Croatian, Czech, Danish, Dutch, English, Estonian, Finnish, French, German, Greek, Hungarian, Italian, Latvian, Lithuanian, Norwegian (Bokmål), Polish, Portuguese, Romanian, Slovak, Slovenian, Spanish and Swedish. Swedish users get "Solceller", "Bilen", "Sveriges
elsystem just nu" and so on; German users get "Stromsystem jetzt: Deutschland".

Regional variants use their base language (`pt-BR` gets Portuguese, `nn` gets Norwegian
Bokmål). Any other language gets English. Numbers and times use your locale's format.

Country names come from the Unicode CLDR database, so they match what your device shows
elsewhere. Sensor and device names are fixed when the integration is set up, in the server
language (Settings → System → General). If you change that language, reload the integration to
rename them. Entity IDs never change.

Found a clumsy translation? Open an issue or a pull request against `i18n/<language>.json`.

## Several cards

You can add the card to several dashboards. They all show the same scene. To show a different
picture on one of them, use `image:` or `images:` ([chapter 8](08-customising.md)).

Next: [6. Your country's power system](06-power-system.md)
