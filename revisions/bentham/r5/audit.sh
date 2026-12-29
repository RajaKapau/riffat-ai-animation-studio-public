#!/usr/bin/env bash
# Reproduce the private baseline inventory in a NEW output folder.
set -euo pipefail
umask 077
base=$(realpath "${1:?path to bent}")
out=$(realpath -m "${2:?new output folder}")
repo=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
here=$(realpath "$(dirname "$0")")
mkdir "$out"
cd "$out"
echo "698cd365176ff614e103975dce2a84b0e3ad7367776ddeb26c05211f6b13f62f  $base/../Bentham-Amethyst-R4-Original-Level4.zip" | sha256sum -c -
unzip -q "$base/../Bentham-Amethyst-R4-Original-Level4.zip" -d copy
(cd copy && sha256sum -c SHA256SUMS > ../checks.log)
(cd "$base/src" && sha256sum -c "$out/copy/inputs.sha256" > "$out/inputs.log")
blender -b --factory-startup --disable-autoexec copy/Scene.blend -t 4 --python-exit-code 1 -P "$here/inventory.py" -- "$base/addons/mmd_tools/core/pmx/__init__.py" "$base/src/Bentham_MMD/Bentham.pmx" "$out" > inventory.log
blender -b --factory-startup --disable-autoexec copy/Scene.blend -t 4 --python-exit-code 1 -P "$repo/.agents/skills/riffat-blender-animation/scripts/check_scene.py" -- Bentham_mesh > reopen.log
for v in Preview Compare; do
 ffmpeg -v error -xerror -i copy/$v.mp4 -f null -
 ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,nb_frames,duration,sample_rate -of csv copy/$v.mp4
done
(cd copy && sha256sum -c SHA256SUMS --quiet)
python3 "$here/textures.py" "$base" "$out"
mkdir rescan
cd rescan
export OPENBLAS_NUM_THREADS=1
blender -b --factory-startup --disable-autoexec ../copy/Scene.blend -t 4 --python-exit-code 1 -P ../copy/verify.py -P ../copy/audit.py -P ../copy/performance.py -P ../copy/intersections.py -- 1 R4_overlaps.csv > repeat.log
for name in measurements framing eyes deform R4_overlaps; do
 cmp "$name.csv" "../copy/$name.csv"
done
for path in ../*.json; do cmp "$path" "$here/evidence/${path##*/}"; done
(cd ../copy && sha256sum --quiet -c "$here/evidence/SHA256SUMS")
echo 'R4 inventory and five QC tables matched.'
