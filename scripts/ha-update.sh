#!/bin/sh
# Update Energy Scene installed with ha-install.sh (run in the Terminal & SSH add-on):
#   sh /config/energy-scene-src/scripts/ha-update.sh      (or /homeassistant/...)
set -e
CONFIG=${CONFIG:-$([ -f /homeassistant/configuration.yaml ] && echo /homeassistant || echo /config)}
SRC="$CONFIG/energy-scene-src"
URL=https://github.com/hkhard/ha-energy-scene.git

# Older installs cloned over SSH with a deploy key. The repo is public now, so switch to HTTPS.
case "$(git -C "$SRC" remote get-url origin)" in
  git@*) git -C "$SRC" remote set-url origin "$URL"
         echo "Switched to $URL. You can delete the old deploy key: rm $CONFIG/.ssh/energy_scene_deploy*" ;;
esac

git -C "$SRC" pull --ff-only --quiet
mkdir -p "$CONFIG/custom_components"
ln -sfn ../energy-scene-src/custom_components/energy_scene "$CONFIG/custom_components/energy_scene"
echo "Updated to $(git -C "$SRC" describe --tags --always). Restarting Home Assistant..."
ha core restart 2>/dev/null || echo "Restart Home Assistant from Settings > System."
