# 6. Sweden's power system

When **Show Sweden's power system** is on (setup step 2), the integration reads Statnett's public
Nordic *driftsdata* feed every **minute**. Svenska kraftnät's own *Kontrollrummet* map is built
on the same data. No account or key is needed.

## The sensors

They live on the device **Sveriges elsystem** (Settings → Devices & services → Energy Scene →
1 device). Power values are in **MW**, shares in **%**.

| Sensor | Meaning |
|---|---|
| Production | Total electricity production in Sweden |
| Consumption | Total consumption in Sweden |
| Hydro power | Hydro production |
| Wind power | Wind production |
| Nuclear power | Nuclear production |
| Thermal power | Thermal production (CHP, condensing) |
| Other production (CHP, solar, ...) | Everything not listed above |
| Import | Sum of all interconnectors bringing power **into** Sweden |
| Export | Sum of all interconnectors sending power **out of** Sweden |
| Net export | Export minus import. **Positive = Sweden exports** |
| Exchange Norway / Finland / Denmark / Germany / Poland / Lithuania | Net flow with that country. **Positive = export from Sweden**, negative = import. The `links` attribute lists each individual cable, for example `SE3-NO1` or `SE4-LT` |
| Wind share | Wind as % of production |
| Fossil-free share | Nuclear + hydro + wind as % of production |

Entity IDs look like `sensor.sveriges_elsystem_exchange_norway`. Open the device page to see
the exact IDs on your system.

You can use these sensors anywhere in Home Assistant: history graphs, automations ("start the
dishwasher when the fossil-free share is above 95 %"), the Energy dashboard and so on.

## How fresh are the numbers?

Statnett publishes two kinds of data at different speeds:

| Data | Updated | Delay |
|---|---|---|
| Interconnector flows (the country chips, import, export, net export) | Every minute | About 1 minute |
| Production, consumption, hydro, wind, nuclear, shares | Every 15 minutes | About 30 minutes |

So the country chips move all the time, while the production boxes and the energy mix change in
steps every 15 minutes. That is how the source works, not a stuck sensor. Every sensor has a
**`measured_at`** attribute with the time of its data, and the *Sweden's power system* panel shows
it next to a clock icon.

## Reading the picture

![Cross-border chips](../screenshot.jpg)

- **Norway** is on the left edge. **Finland, Denmark, Germany, Poland and Lithuania** are on the
  right edge, where the detected power lines leave the picture.
- Each chip shows the flag, an arrow and the power:
  - **Green with →** : Sweden **exports** to that country.
  - **Red with ←** : Sweden **imports** from that country.
- Dots run along the power line from the nearest pylon to the edge, in the direction the power
  actually flows. The line changes colour when the direction flips.
- The **Wind**, **Hydro** and **Nuclear** boxes are anchored to the wind farm, dam and nuclear plant
  in the drawing, with a bar showing their share of production.

## Turning it off

Run **Reconfigure** on the integration and switch off **Show Sweden's power system** in step 2.
The sensors and the grid elements in the picture disappear. Your house boxes stay.

## Data source and accuracy

- Source: `driftsdata.statnett.no` (Statnett, the Norwegian grid operator). It publishes the
  Nordic overview and physical flows on every interconnector.
- The values are near-real-time operational data and may differ slightly from Svenska kraftnät's
  final settlement figures.
- If the feed is unreachable, the sensors become *unavailable* until the next successful poll.
  The rest of the card keeps working.

Next: [7. Animation and weather](07-animation.md)
