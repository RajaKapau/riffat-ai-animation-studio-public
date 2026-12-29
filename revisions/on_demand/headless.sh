#!/bin/sh
# Offline CPU rendering after restore.py. No transfer or remote calls.
set -eu
test "$(blender -v | head -1)" = "Blender 4.3.2"
test -f Scene.blend && test -f music.wav
case "${1:-}" in
    smoke) set -- -f 3 ;;
    full) set -- -s 1 -e 120 -a ;;
    *) echo "Choose smoke or full" >&2; exit 2 ;;
esac
mkdir frames
blender -b --factory-startup --disable-autoexec -t 2 "$PWD/Scene.blend" \
    --python-exit-code 2 -F PNG -o "$PWD/frames/####" "$@"
