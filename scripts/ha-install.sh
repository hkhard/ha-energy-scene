#!/bin/sh
# Install Energy Scene from GitHub without HACS. Run in the "Terminal & SSH" add-on:
#
#   curl -fsSL https://raw.githubusercontent.com/hkhard/ha-energy-scene/main/scripts/ha-install.sh | sh
#
# It clones the repo into /config/energy-scene-src, links the integration into
# /config/custom_components/energy_scene and restarts Home Assistant.
# Update later with:  sh /config/energy-scene-src/scripts/ha-update.sh
set -e
REPO=${REPO:-https://github.com/hkhard/ha-energy-scene.git}
CONFIG=${CONFIG:-$([ -f /homeassistant/configuration.yaml ] && echo /homeassistant || echo /config)}
SRC="$CONFIG/energy-scene-src"
DEST="$CONFIG/custom_components/energy_scene"

if [ -d "$SRC/.git" ]; then
  echo "Already installed in $SRC. Use: sh $SRC/scripts/ha-update.sh"
  exit 0
fi
if [ -e "$DEST" ] && [ ! -L "$DEST" ]; then
  echo "$DEST already exists (installed with HACS or by hand)."
  echo "Update it there, or remove it first if you want to switch to this script."
  exit 1
fi

git clone --quiet "$REPO" "$SRC"
mkdir -p "$CONFIG/custom_components"
ln -sfn ../energy-scene-src/custom_components/energy_scene "$DEST"
echo "Installed $(git -C "$SRC" describe --tags --always). Restarting Home Assistant..."
ha core restart 2>/dev/null || echo "Restart Home Assistant from Settings > System."
