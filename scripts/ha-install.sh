#!/bin/sh
# First-time install of Energy Scene from the private GitHub repo on a Home Assistant box.
# Run in the "Terminal & SSH" (or "Advanced SSH & Web Terminal") add-on:
#
# The repo is private, so paste this file into the terminal (e.g. `nano /config/ha-install.sh`)
# and run:  sh /config/ha-install.sh
#
# Step 1 creates a read-only deploy key and prints it. Add it on GitHub
# (repo > Settings > Deploy keys > Add deploy key, leave "Allow write access" off),
# then run the script again: step 2 clones the repo, links the integration and restarts HA.
set -e
REPO=${REPO:-git@github.com:hkhard/ha-energy-scene.git}
CONFIG=${CONFIG:-$([ -f /homeassistant/configuration.yaml ] && echo /homeassistant || echo /config)}
SRC="$CONFIG/energy-scene-src"
KEY="$CONFIG/.ssh/energy_scene_deploy"

if [ -d "$SRC/.git" ]; then
  echo "Already installed in $SRC. Use: sh $SRC/scripts/ha-update.sh"
  exit 0
fi

mkdir -p "$CONFIG/.ssh"
chmod 700 "$CONFIG/.ssh"
if [ ! -f "$KEY" ]; then
  ssh-keygen -t ed25519 -N "" -C "energy-scene@home-assistant" -f "$KEY" >/dev/null
fi

export GIT_SSH_COMMAND="ssh -i $KEY -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"
if ! git ls-remote "$REPO" >/dev/null 2>&1; then
  echo
  echo "Add this public key as a read-only deploy key on GitHub:"
  echo "  https://github.com/hkhard/ha-energy-scene/settings/keys/new"
  echo
  cat "$KEY.pub"
  echo
  echo "Then run this script again."
  exit 1
fi

git clone "$REPO" "$SRC"
mkdir -p "$CONFIG/custom_components"
ln -sfn ../energy-scene-src/custom_components/energy_scene "$CONFIG/custom_components/energy_scene"
echo "Installed $(git -C "$SRC" describe --tags --always). Restarting Home Assistant..."
ha core restart 2>/dev/null || echo "Restart Home Assistant from Settings > System."
