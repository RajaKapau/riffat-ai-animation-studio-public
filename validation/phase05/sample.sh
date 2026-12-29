set -eu
export HOME="$(mktemp -d)" 
export XDG_CONFIG_HOME="$HOME/config" XDG_CACHE_HOME="$HOME/cache" XDG_DATA_HOME="$HOME/data"
mkdir samples
"${BLENDER:-blender}" -b -t 2 --factory-startup --offline-mode --disable-autoexec --python-exit-code 9 Dance.blend -P inspect_scene.py -o //samples/#### -F PNG -f 1,61,120
