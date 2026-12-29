set -eu
export HOME="$PWD/profile" XDG_CONFIG_HOME="$PWD/profile/config" XDG_CACHE_HOME="$PWD/profile/cache" XDG_DATA_HOME="$PWD/profile/data"
mkdir -p "$HOME"
for f in deps/*.zip; do
unzip -p "$f" '*blender_manifest.toml' | grep -E '^(id|version|blender_version)'
blender -b -t 2 --offline-mode --command extension install-file -r user_default -e "$PWD/$f"
done
for run in 1 2; do blender -b -t 2 --offline-mode --python-exit-code 9 -P inspect_ops.py; done
