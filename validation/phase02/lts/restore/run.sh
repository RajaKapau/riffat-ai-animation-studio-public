#!/usr/bin/env bash
set -eu
export HOME="$PWD/clean" XDG_CONFIG_HOME="$PWD/clean/config" XDG_CACHE_HOME="$PWD/clean/cache"
test ! -e frames || { echo "Run inside a fresh directory" >&2; exit 1; }
mkdir -p frames "$HOME"
B=(blender -b -t 2 --factory-startup -Y --python-exit-code 9)
"${B[@]}" -P smoke_test.py > author.log 2>&1
"${B[@]}" smoke_test_packed.blend -P verify.py > verify.log 2>&1
for f in 1 36 72; do
 timeout 60 "${B[@]}" smoke_test_packed.blend -E CYCLES -o //frames/c#### -F PNG -f "$f" > "cpu$f.log" 2>&1
 python check.py frames/c$(printf '%04d' "$f").png
done
timeout 240 env EGL_LOG_LEVEL=debug "${B[@]}" smoke_test_packed.blend -E BLENDER_EEVEE_NEXT --python-expr 'import bpy; bpy.context.scene.eevee.taa_render_samples=1' -o //frames/e#### -F PNG -f 36 > eevee.log 2>&1 || echo "eevee exit $?" >> eevee.log
timeout 180 "${B[@]}" smoke_test_packed.blend -o //frames/s#### -F PNG -s 10 -e 21 -a > sequence.log 2>&1
python check.py frames/s*.png
ffmpeg -loglevel error -y -framerate 24 -start_number 10 -i frames/s%04d.png -frames:v 12 -c:v libx264 -pix_fmt yuv420p -movflags +faststart preview.mp4
ffprobe -v error -count_frames -show_streams -show_format -of json preview.mp4 > probe.json
ffmpeg -v error -xerror -i preview.mp4 -f null -
