#!/usr/bin/env bash
# Inputs are extracted private packages. Candidate and renders go into a new directory.
set -euo pipefail
[[ $# == 4 ]] || { echo 'Usage: bash replay.sh R51B-Scene R51B1-Scene R51B2-Scene NEW_WORKSPACE'; exit 1; }
d=$(cd "$(dirname "$0")" && pwd)
src=$(realpath "$1")
history=$(realpath "$2")
second=$(realpath "$3")
mkdir "$4"
cd "$4"
mkdir old mid revised review stills clips waist detail
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR="$PWD/cache"
run_blender() {
  local dir=$1 step=$2
  shift 2
  blender -b --factory-startup --disable-autoexec "$dir/Scene.blend" -t 4 --python-exit-code 1 -P "$d/$step.py" -- "$d/bentham.json" "$@"
}
hash=$(python3 -c "import sys,json;print(json.load(open(sys.argv[1]))['approved_reference']['scene_sha256'])" "$d/bentham.json")
printf '%s  %s\n' "$hash" "$history/Scene.blend" | sha256sum -c -
printf '%s  %s\n' eaef46800b099f07dd50fc318953af73fcbebd89cc21330eb6af4c65c4ba3c27 "$second/Scene.blend" | sha256sum -c -
run_blender "$src" build candidate
run_blender "$src" ../r51b1/reference revised/ref.json
for version in old mid revised;do
  case "$version" in
    old) dir=$history;folder=old;tags=567;;
    mid) dir=$second;folder=mid;tags=67;;
    revised) dir=candidate;folder=stills;tags=67;;
  esac
  run_blender "$dir" ../r51b2/audit "$version" "$src/Scene.blend" "$dir/Scene.blend"
  run_blender "$dir" ../r51b2/layers "$version/layers.csv"
  run_blender "$dir" views "$folder" 864 10 0,1,2,3,4,5,10,13 "$tags"
  run_blender "$dir" views "$folder" 960 12 6,7 "$tags"
  run_blender "$dir" views "$folder" 540 6 8,9,11,12 "$tags"
done
for ext in csv json;do
  cp old/layers."$ext" revised/b1_layers."$ext"
  cp mid/layers."$ext" revised/b2_layers."$ext"
done
run_blender candidate ../r51b1/regression revised revised/ref.json
run_blender candidate stress revised/stress.json
run_blender candidate visibility revised/visibility.json
python3 "$d/../r51b1/contours.py" "$d/bentham.json" old old/Legacy.png
cp old/contour.json revised/legacy_grid.json
python3 "$d/measure.py" "$d/bentham.json" old/local.npz mid/local.npz revised/local.npz review
python3 "$d/validate.py" revised
bash "$d/sheets.sh"
run_blender candidate views waist 450 5 14,15,16,17 567
bash "$d/waist.sh"
run_blender candidate detail detail 1440 12 borders 567
run_blender candidate fold detail 648 8 full 567
bash "$d/details.sh"
run_blender candidate views clips 252 4 animation 567
bash "$d/preview.sh" > video.json
