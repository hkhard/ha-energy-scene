# 3. Installation and updates

There are two ways to install. Pick one, not both.

| | Marketplace or HACS (recommended) | Install script |
|---|---|---|
| Updates | Update button in Home Assistant | One terminal command |
| Needs | Home Assistant 2026.11 or later, or [HACS](https://hacs.xyz/docs/use/) on older versions | The Terminal & SSH add-on |

## 3.1 Install from the Marketplace (or HACS)

The Marketplace is built into Home Assistant from version 2026.11, under **Settings → Marketplace**.
It replaces HACS. On older versions, use HACS. The steps are the same.

[![Open your Home Assistant instance and open this repository in the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=hkhard&repository=ha-energy-scene&category=integration)

Click the button above. It opens the Marketplace, or HACS on older versions, and offers to add
the repository. Or do it by hand:

1. Search the Marketplace for **Energy Scene**. If it is not listed yet, add it as a custom
   repository: open the menu (three dots, top right), then **Custom repositories**.
   Repository: `https://github.com/hkhard/ha-energy-scene`. Type: **Integration**. Click **Add**.
2. Open **Energy Scene** and click **Download** (or **Install**).
3. HACS needs a restart (**Settings → System → Restart**). The Marketplace does not on a first
   install.
4. Continue with [3.3 Check that it worked](#33-check-that-it-worked).

You do not need to add the card yourself. The integration registers it as a dashboard resource
when Home Assistant starts.

## 3.2 Install with the script

Use this if you have neither the Marketplace nor HACS, or want to follow the `main` branch.

1. **Settings → Add-ons → Add-on store**, then install **Terminal & SSH**.
2. Start it, and turn on **Show in sidebar**.
3. Open **Terminal** from the sidebar and run:

```sh
curl -fsSL https://raw.githubusercontent.com/hkhard/ha-energy-scene/main/scripts/ha-install.sh | sh
```

It clones the repo into `/config/energy-scene-src`, links the integration into
`/config/custom_components/energy_scene` and restarts Home Assistant. You should see something
like `Installed v0.3.5. Restarting Home Assistant...`.

> On Home Assistant OS the config folder is `/config` inside the add-on terminal (newer add-on
> versions also show it as `/homeassistant`). The scripts detect which one you have.

<details>
<summary>Doing it by hand instead of the script</summary>

```sh
CONFIG=/config
git clone https://github.com/hkhard/ha-energy-scene.git $CONFIG/energy-scene-src
mkdir -p $CONFIG/custom_components
ln -sfn ../energy-scene-src/custom_components/energy_scene $CONFIG/custom_components/energy_scene
ha core restart
```
</details>

<details>
<summary>No terminal, no Marketplace and no HACS? Copy the folder</summary>

Download the latest release from
[GitHub releases](https://github.com/hkhard/ha-energy-scene/releases) and copy
`custom_components/energy_scene` into `/config/custom_components/` with the Samba or File editor
add-on. Then restart Home Assistant. You will have to repeat this for every update.
</details>

## 3.3 Check that it worked

After the restart, go to **Settings → Devices & services → Add integration** and search for
**Energy Scene**. If it shows up, continue with [chapter 4](04-setup.md).

## Updating

**Marketplace or HACS.** A new version shows up under **Settings → Updates**. Install it and
restart Home Assistant when it asks.

**Script.** Run this in the terminal. It pulls the latest version and restarts Home Assistant.

```sh
sh /config/energy-scene-src/scripts/ha-update.sh
```

Either way, **reload the browser** after the restart (Cmd+Shift+R or Ctrl+Shift+R). The card's
resource URL gets a new `?v=` number on every version, so browsers and the companion apps fetch
the new card automatically. Your scene, settings and sensors are kept across updates.

To see which version you have, open **Settings → Devices & services → Energy Scene**, or with the
script install run `git -C /config/energy-scene-src describe --tags`.

## Moving from the script to the Marketplace or HACS

The script installs a link from `custom_components/energy_scene` to the git checkout. Remove the
link first, so the Marketplace does not write into the checkout:

```sh
rm /config/custom_components/energy_scene     # removes the link only, not your scene
```

Then follow [3.1](#31-install-from-the-marketplace-or-hacs). Your scene, settings and sensors are kept. When it works,
delete the checkout:

```sh
rm -rf /config/energy-scene-src
```

**Installed before the repo was public?** Early installs used a read-only deploy key. It is no
longer needed. Run `ha-update.sh` twice: the first run fetches the new script, the second switches
the checkout to HTTPS. Then delete the key file (`rm /config/.ssh/energy_scene_deploy*`) and the
deploy key on GitHub (repo → **Settings → Deploy keys**).

## Moving to another Home Assistant box

Install on the new box as above. Back up and restore `/config/www/energy_scene/` if you want to
keep the current drawing without paying for a new one.

Next: [4. Setting up your scene](04-setup.md)
