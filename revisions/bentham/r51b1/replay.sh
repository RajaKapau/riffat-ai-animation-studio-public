#!/usr/bin/env bash
# Use a fresh private workspace, never the repository.
set -euo pipefail
[[ $# == 3 ]] || { echo 'Usage: bash replay.sh R51B-Scene REF-01 NEW_DIR'; exit 1; }
d=$(cd "$(dirname "$0")" && pwd)
src=$(realpath "$1")
refs=$(realpath "$2")
mkdir "$3"
cd "$3"
mkdir final plates review frames
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR="$PWD/cache"
run_blender() {
  local dir=$1 step=$2
  shift 2
  blender -b --factory-startup --disable-autoexec "$dir/Scene.blend" -t 4 --python-exit-code 1 -P "$d/$step.py" -- "$d/bentham.json" "$@"
}
run_blender "$src" build candidate
run_blender "$src" reference final/ref.json
run_blender candidate audit final "$src/Scene.blend" candidate/Scene.blend
run_blender candidate regression final final/ref.json
run_blender candidate layers final/layers.csv
run_blender candidate stress final/stress.json
python3 "$d/contours.py" "$d/bentham.json" final review/Overlay.png
python3 "$d/validate.py" final
run_blender candidate views plates 864 10 0,1,2,3,4,5,10 567
run_blender candidate views plates 960 12 6,7 567
run_blender candidate views plates 540 6 8,9,11,12 567
bash "$d/sheets.sh" "$refs"
run_blender candidate views frames 252 4 animation 567
bash "$d/preview.sh"
