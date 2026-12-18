# 6. Your country's power system

In setup step 2, **Power system to show** picks a country. The integration then reads that
country's production, consumption and cross-border flows from a free public source. No account
or key is needed. Pick **None** to leave the grid out.

## Countries and sources

| Countries | Source | Production and consumption | Cross-border flows |
|---|---|---|---|
| Sweden, Norway, Finland, Denmark, Estonia, Latvia, Lithuania | [Statnett driftsdata](https://driftsdata.statnett.no/) (the feed behind Svenska kraftnät's *Kontrollrummet*) | Per 15 min, about 30 min late | Physical, every minute |
| France | [RTE eCO2mix](https://www.rte-france.com/eco2mix) (French grid operator) | Per 15 min, about 30 min late | Scheduled (commercial) exchange per border, per 15 min |
| Germany, Netherlands, Belgium, Austria, Switzerland, Czechia, Poland, Italy, Spain, Portugal, Ireland, Great Britain, Slovakia, Hungary, Slovenia, Croatia, Romania, Bulgaria, Greece, Luxembourg | [Energy-Charts](https://www.energy-charts.info/) by Fraunhofer ISE (data from ENTSO-E and the grid operators) | Per 15 min or per hour, **1 to 5 hours late** | Physical, same delay |

How often it asks: Statnett every minute, RTE every 5 minutes, Energy-Charts every 10 minutes.
Energy-Charts limits how often each user may ask, so it is not polled faster.

Why not one source for all? ENTSO-E's Transparency Platform covers every country but needs a
personal token and is about as late as Energy-Charts. Statnett and RTE are much fresher for their
countries, so they are used where they exist.

## The sensors

They live on one device, for example **Sveriges elsystem** or **Germany power system**
(Settings → Devices & services → Energy Scene → 1 device). Power values are in **MW**, shares
in **%**. Only the types the source reports for your country are created. Germany has no
nuclear sensor, for example.

| Sensor | Meaning | Countries |
|---|---|---|
| Production | Total electricity production | All |
| Consumption | Total consumption (load) | All except Great Britain |
| Hydro power, Wind power | Production of that type | All |
| Nuclear power | Nuclear production | Where it exists |
| Solar power | Solar production | France and the Energy-Charts countries |
| Fossil power | Gas, coal, lignite and oil | France and the Energy-Charts countries |
| Thermal power | Thermal production (CHP, condensing). Statnett does not split fossil from bio | Nordic and Baltic |
| Other production | Everything not listed above (biomass, waste, geothermal, batteries; for the Nordic countries also CHP and solar) | All |
| Import, Export | Sum of all borders bringing power in, or sending it out | All |
| Net export | Export minus import. **Positive = your country exports** | All |
| Exchange *country* | Net flow with one neighbour. **Positive = export to it**, negative = import. Nordic sensors have a `links` attribute with each cable, for example `SE3-NO1` | All |
| Wind share | Wind as % of production | All |
| Fossil-free share | Production minus fossil, as % of production. For the Nordic countries it is a lower bound: nuclear + hydro + wind, because thermal and "other" are not split | All |

France reports **Germany and Belgium as one border**. It shows as *Germany & Belgium* with both
flags, and its sensor ends in `exchange_debe`.

Every sensor has the attributes `country`, `source` and **`measured_at`**, the time of its data.
Entity IDs look like `sensor.sveriges_elsystem_net_export`. Open the device page to see the
exact IDs on your system.

You can use these sensors anywhere in Home Assistant: history graphs, automations ("start the
dishwasher when the fossil-free share is above 95 %"), the Energy dashboard and so on.

## How fresh are the numbers?

The sources publish at different speeds (see the table above). In Sweden the country chips move
every minute, while the production boxes and the energy mix change in steps every 15 minutes. In
Germany everything is one to two hours old, and in the Netherlands it can be five. That is how
the sources work, not a stuck sensor.

The power system panel shows the time of the production data next to a clock icon. If a source
is briefly unreachable, the sensors keep their last values and `measured_at` shows how old they
are.

## Reading the picture

![Cross-border chips](../screenshot.jpg)

- The neighbours sit at the left and right edges, where the detected power lines leave the
  picture. Sweden has Norway on the left and the rest on the right. Countries with many
  neighbours, like Germany, use both edges.
- Each chip shows the flag, an arrow and the power:
  - **Green with →** : your country **exports** to that country.
  - **Red with ←** : your country **imports** from that country.
- Dots run along the power line from the nearest pylon to the edge, in the direction the power
  actually flows. The line changes colour when the direction flips.
- The **Wind**, **Hydro**, **Nuclear**, **Solar** and **Fossil** boxes are anchored to the wind
  farm, dam, nuclear plant, solar park and heating plant in the drawing, when the drawing has one.
  A bar shows their share of production.
- The panel title follows the country, for example *Elsystemet i Tyskland just nu*.
- Without a local wind sensor, the turbines spin with the country's wind production compared with
  its installed wind power.

## Changing country or turning it off

Run **Reconfigure** on the integration and change **Power system to show** in step 2. The old
country's sensors are removed and the new ones are created. Pick **None** to remove the grid
sensors and the grid elements in the picture. Your house boxes stay.

## Data source and accuracy

- Statnett: `driftsdata.statnett.no`. Near-real-time operational data. It may differ slightly from
  Svenska kraftnät's final settlement figures.
- RTE: `odre.opendatasoft.com`, dataset *eco2mix-national-tr* (real-time data). The per-border
  numbers are scheduled exchanges. The physical total can differ a little.
- Energy-Charts: `api.energy-charts.info`. Data licensed CC BY 4.0, from ENTSO-E and the
  grid operators. The newest value is sometimes wrong at the source. Values above 150 GW are
  ignored and the previous quarter hour is used instead.
- If a source is unreachable at startup, the sensors are *unavailable* until the first successful
  poll. The rest of the card keeps working.

Next: [7. Animation and weather](07-animation.md)
