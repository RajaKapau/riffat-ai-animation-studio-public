set -eu
export HOME="$PWD/profile" XDG_CONFIG_HOME="$PWD/profile/config" XDG_CACHE_HOME="$PWD/profile/cache" XDG_DATA_HOME="$PWD/profile/data"
for run in 1 2; do blender -b -t 2 --offline-mode --python-exit-code 9 -P rna.py; done
grep -nE 'is_vrm1|bones_are_correctly_assigned|Please set the version' profile/config/blender/*/extensions/user_default/vrm/importer/import_scene.py
