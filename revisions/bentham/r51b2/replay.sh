#!/usr/bin/env bash
# Pass two extracted private source packages and a fresh destination outside Git.
set -euo pipefail
[[ $# == 3 ]] || { echo 'Usage: bash replay.sh R51B-Scene R51B1-Scene NEW_WORKSPACE'; exit 1; }
d=$(cd "$(dirname "$0")" && pwd)
src=$(realpath "$1")
history=$(realpath "$2")
mkdir "$3"
cd "$3"
mkdir old revised review stills clips
export OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR="$PWD/cache"
run_blender() {
  local dir=$1 step=$2
  shift 2
  blender -b --factory-startup --disable-autoexec "$dir/Scene.blend" -t 4 --python-exit-code 1 -P "$d/$step.py" -- "$d/bentham.json" "$@"
}
printf '%s  %s\n' 47e9f079b8dc38ac31efc9767454fa03acd26f12d3ceeb7807942c59777c9e56 "$history/Scene.blend" | sha256sum -c -
run_blender "$src" build candidate
run_blender "$src" ../r51b1/reference revised/ref.json
for version in old revised;do
  if [[ $version == old ]];then dir=$history;else dir=candidate;fi
  run_blender "$dir" audit "$version" "$src/Scene.blend" "$dir/Scene.blend"
  run_blender "$dir" layers "$version/layers.csv"
done
run_blender candidate ../r51b1/regression revised revised/ref.json
run_blender candidate ../r51b1/stress revised/stress.json
python3 "$d/measure.py" "$d/bentham.json" old/local.npz revised/local.npz review
cp old/layers.json revised/legacy_layers.json
cp old/layers.csv revised/legacy_layers.csv
python3 "$d/validate.py" revised
for dir in "$history" candidate;do
  if [[ $dir == "$history" ]];then folder=old;tags=567;else folder=stills;tags=67;fi
  run_blender "$dir" views "$folder" 864 10 0,1,2,3,4,5,10,13 "$tags"
  run_blender "$dir" views "$folder" 960 12 6,7 "$tags"
  run_blender "$dir" views "$folder" 540 6 8,9,11,12 "$tags"
done
bash "$d/sheets.sh"
mkdir waist
run_blender candidate views waist 450 5 14,15,16,17 567
bash "$d/waist.sh"
run_blender candidate views clips 252 4 animation 567
bash "$d/preview.sh"
