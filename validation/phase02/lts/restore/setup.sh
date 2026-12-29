#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PATH="${BLENDER_DIR:?absolute Blender directory required}:$PATH"
test "$(blender --version | head -1)" = "Blender $(cat version)"
bash acquire.sh
export HOME="$PWD/profile" XDG_CONFIG_HOME="$PWD/profile/config" XDG_CACHE_HOME="$PWD/profile/cache" XDG_DATA_HOME="$PWD/profile/data"
mkdir -p "$HOME"
while read -r hash file; do
  unzip -p "deps/$file" '*blender_manifest.toml' | grep -E '^(id|version|blender_version)'
  blender -b -t 2 --offline-mode --command extension install-file -r user_default -e "$PWD/deps/$file"
done <pins
bash retest.sh
