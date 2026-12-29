#!/usr/bin/env bash
# Five arguments, paths may contain spaces. Keep everything outside Git.
set -euo pipefail
[[ $# == 5 ]] || { echo "Usage: bash replay.sh R51-B R4Original R4Support REF01 NEW_WORKSPACE"; exit 1; }
d=$(cd "$(dirname "$0")" && pwd)
a=$(realpath "$1")
orig=$(realpath "$2")
support=$(realpath "$3")
ref=$(realpath "$4")
mkdir "$5"
cd "$5"
mkdir review results stills
export OPENBLAS_NUM_THREADS=1
export MPLCONFIGDIR="$PWD/mpl"
cfg="$d/bentham-v1.json"
run_blender() {
  local input=$1 script=$2
  shift 2
  blender -b --factory-startup --disable-autoexec "$input/Scene.blend" -t 4 --python-exit-code 1 -P "$d/$script.py" -- "$cfg" "$@"
}
printf '%s  %s\n' 2ac814df9c038a1d58522eb98c8ad5141f19f30aec33c2f5b92bffa136e6b64e "$a/Scene.blend" | sha256sum -c -
run_blender "$a" build candidate
run_blender "$a" audit results "$orig/Scene.blend" "$support/Scene.blend" "$a/Scene.blend" candidate/Scene.blend
run_blender candidate sequence results
python3 "$d/validate.py" results "$d/../r51/checks.json"
python3 "$d/overlays.py" "$cfg" results/local.npz review/Overlay.png
run_blender candidate views stills 864 18 012345 ABCD
run_blender candidate views stills 1240 24 67 ABCD
run_blender candidate views stills 720 14 89 AC
bash "$d/sheets.sh" "$ref"
