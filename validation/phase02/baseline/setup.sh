set -eu
mkdir -p deps
for repo in MMD-Blender/blender_mmd_tools/releases/tags/v4.5.14 saturday06/VRM-Addon-for-Blender/releases/tags/v4.10.5; do
curl -fsSL "https://api.github.com/repos/$repo" -o deps/${repo##*/}.json
done
python fetch.py
set -eu
export HOME="$PWD/profile" XDG_CONFIG_HOME="$PWD/profile/config" XDG_CACHE_HOME="$PWD/profile/cache" XDG_DATA_HOME="$PWD/profile/data"
mkdir -p "$HOME"
for f in deps/*.zip; do
unzip -p "$f" '*blender_manifest.toml' | grep -E '^(id|version|blender_version)'
blender -b -t 2 --offline-mode --command extension install-file -r user_default -e "$PWD/$f"
done
