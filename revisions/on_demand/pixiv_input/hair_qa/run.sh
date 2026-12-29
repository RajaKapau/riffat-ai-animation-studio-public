#!/bin/bash
set -eu
cd "$(dirname "$0")"
function run_blender() {
 blender --factory-startup -b -Y "$1" -t 4 --python-exit-code 1 -P "$2.py" -- "$3" >"$3.log" 2>&1
}
run_blender ../Salsa-QC.blend sim sim
run_blender ../Salsa-QC.blend bake bake
run_blender Salsa-Hair.blend check random
run_blender Salsa-Hair.blend check reverse
run_blender ../Salsa-QC.blend check frozen
run_blender Salsa-Hair.blend pivot pivot
python report.py | tee results.log
