#!/bin/sh
# Update Energy Scene on a Home Assistant box (run in the SSH / Terminal add-on):
#   sh /config/energy-scene-src/scripts/ha-update.sh      (or /homeassistant/...)
set -e
CONFIG=${CONFIG:-$([ -f /homeassistant/configuration.yaml ] && echo /homeassistant || echo /config)}
SRC="$CONFIG/energy-scene-src"
export GIT_SSH_COMMAND="ssh -i $CONFIG/.ssh/energy_scene_deploy -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new"

git -C "$SRC" pull --ff-only
mkdir -p "$CONFIG/custom_components"
ln -sfn ../energy-scene-src/custom_components/energy_scene "$CONFIG/custom_components/energy_scene"
echo "Updated to $(git -C "$SRC" describe --tags --always). Restarting Home Assistant..."
ha core restart 2>/dev/null || echo "Restart Home Assistant from Settings > System."
