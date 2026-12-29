#!/usr/bin/env bash
# Run from a complete checkout with the approved R5.3 D distribution in a private directory.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(realpath "$here/../../..")
base=$(realpath "$1")
work=$(realpath -m "$2")
case "$work/" in "$repo/"*|"$base/"*) echo 'Pilih direktori privat baru di luar repo dan paket sumber.' >&2;exit 1;;esac
test -f "$base/Scene.blend"
mkdir "$work"
cd "$work"
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir qc Review package
function evaluate_scene() {
    local scene=$1 script=$2
    shift 2
    blender -b --factory-startup --disable-autoexec "$scene/Scene.blend" -t 4 --python-exit-code 1 -P "$script" -- "$@"
}
actor="$here/profiles/bentham.json"
evaluate_scene "$base" "$here/../r53/capture.py" source D
evaluate_scene "$base" "$here/stage.py"
python3 "$here/cues.py" D/rig.npz stage.npz "$base/waw 2.wav" >qc/cues.json
python3 "$here/cinema.py" D/rig.npz "$actor" "$here/profiles/bars.json" qc/cues.json tracks.npz
python3 "$here/audit.py" D tracks.npz "$actor" qc
g++ -O3 -shared -fPIC "$here/sight.cpp" -o sight.so
python3 "$here/visibility.py" D "$actor" tracks.npz qc/visibility.json
cp -r "$base"/{tex,*.wav,ASSET_CREDITS.md,inputs.sha256} package
cp tracks.npz package
evaluate_scene "$base" "$here/build_scene.py" tracks.npz package/Scene.blend E
evaluate_scene package "$here/verify.py" qc/verify.json D/rig.npz
python3 "$here/test_cinema.py" -v
if [[ ${PREVIEW:-0} == 1 ]];then
    python3 "$here/preview.py" D "$base" ABCDE frames "$here/../r53/profiles/bentham.json"
    python3 "$here/movies.py" "$base/waw 2.wav" A B C D E AE ABCDE
    python3 "$here/video_qc.py" Review qc/videos.json
fi
