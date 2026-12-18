# 3. Installation and updates

The repository is private, so it is not in HACS. Instead your Home Assistant box gets its own
**read-only deploy key** for the repo. It clones the code into `/config/energy-scene-src` and links
the integration into `/config/custom_components/energy_scene`. Updating is then a single command.

> On Home Assistant OS the config folder is `/config` inside the add-on terminal (newer add-on
> versions also show it as `/homeassistant`). The scripts detect which one you have.

## 3.1 Open a terminal on Home Assistant

1. **Settings → Add-ons → Add-on store**, then install **Terminal & SSH**.
2. Start it, and turn on **Show in sidebar**.
3. Open **Terminal** from the sidebar.

## 3.2 Run the install script (first time)

Ask the repo owner for `scripts/ha-install.sh`, or copy it from GitHub (you need read access to the
repo). Then, in the terminal:

```sh
nano /config/ha-install.sh      # paste the script, then Ctrl+O, Enter, Ctrl+X
sh /config/ha-install.sh
```

The first run creates a key and prints something like:

```
Add this public key as a read-only deploy key on GitHub:
  https://github.com/hkhard/ha-energy-scene/settings/keys/new

ssh-ed25519 AAAAC3Nza... energy-scene@home-assistant
```

## 3.3 Add the deploy key on GitHub

The repo owner does this step (or anyone with admin rights on the repo):

1. Open the link printed above (repo → **Settings → Deploy keys → Add deploy key**).
2. Title: for example `Home Assistant (hemma)`.
3. Key: paste the whole `ssh-ed25519 ...` line.
4. Leave **Allow write access** off.
5. Click **Add key**.

## 3.4 Run the script again

```sh
sh /config/ha-install.sh
```

This time it clones the repo, creates the link in `custom_components` and restarts Home Assistant.
You should see something like `Installed v0.3.2. Restarting Home Assistant...`.

<details>
<summary>Doing it by hand instead of the script</summary>

```sh
CONFIG=/config
mkdir -p $CONFIG/.ssh && chmod 700 $CONFIG/.ssh
ssh-keygen -t ed25519 -N "" -C energy-scene -f $CONFIG/.ssh/energy_scene_deploy
cat $CONFIG/.ssh/energy_scene_deploy.pub        # add as deploy key on GitHub
export GIT_SSH_COMMAND="ssh -i $CONFIG/.ssh/energy_scene_deploy -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"
git clone git@github.com:hkhard/ha-energy-scene.git $CONFIG/energy-scene-src
mkdir -p $CONFIG/custom_components
ln -sfn ../energy-scene-src/custom_components/energy_scene $CONFIG/custom_components/energy_scene
ha core restart
```
</details>

<details>
<summary>No terminal? Copy the folder manually</summary>

Download the repo as a ZIP from GitHub (Code → Download ZIP) and copy
`custom_components/energy_scene` into `/config/custom_components/` with the Samba or File editor
add-on. Then restart Home Assistant. You will have to repeat this for every update.
</details>

## 3.5 Check that it worked

After the restart, go to **Settings → Devices & services → Add integration** and search for
**Energy Scene**. If it shows up, continue with [chapter 4](04-setup.md).

## Updating

Run this in the terminal:

```sh
sh /config/energy-scene-src/scripts/ha-update.sh
```

It pulls the latest version, refreshes the link and restarts Home Assistant. After the restart,
**reload the browser** (Cmd+Shift+R or Ctrl+Shift+R). The card's resource URL gets a new `?v=`
number on every version, so browsers and the companion apps fetch the new card automatically.

Your scene, settings and sensors are kept across updates.

To see which version you have:

```sh
git -C /config/energy-scene-src describe --tags
```

## Moving to another Home Assistant box

Run the install script on the new box. It creates a new key that you add as another deploy key.
Back up and restore `/config/www/energy_scene/` if you want to keep the current drawing without
paying for a new one.

Next: [4. Setting up your scene](04-setup.md)
