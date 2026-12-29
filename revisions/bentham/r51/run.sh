#!/usr/bin/env bash
# Execute only on a trusted R4 Original package, under Blender 4.3.2.
set -euo pipefail
umask 077
D=$(realpath "$(dirname "$0")")
src=$(realpath "$1")
role=$(realpath "$2")
work=$(realpath -m "$3")
test ! -e "$work"
mkdir -p "$work"
(cd "$src" && sha256sum --quiet -c "$D/../r5/evidence/SHA256SUMS")
if [[ $# -ge 4 ]]; then lib=$(realpath "$4");fi
cd "$work"
export OPENBLAS_NUM_THREADS=1
run(){ blender -b --factory-startup --disable-autoexec "$1" -t 4 --python-exit-code 1 -P "$D/$2.py" -- "${@:3}"; }
python3 "$D/metadata.py" "$role" metadata.json
cmp metadata.json "$D/metadata.json"
check(){ run "$1" regression "$D/bentham-v1.json" "$2.json" && cmp base.json "$2.json"; }
build(){ run "$src/Scene.blend" build "$role" "$1" "$D/silver-palace-v1.json" "$D/bentham-v1.json" "${@:2}"; }
check "$src/Scene.blend" base
build B
check B/Scene.blend B
cmp B/assignments.json "$D/mappings.json"
if [[ $# -lt 4 ]];then exit 0;fi
build Csafe "$lib"
check Csafe/Scene.blend Csafe
for v in A B C; do
 scene="$src/Scene.blend"
 if [[ $v == B ]]; then scene=B/Scene.blend; fi
 if [[ $v == C ]]; then scene=Csafe/Scene.blend; fi
 run "$scene" views plates "$v" 608 16 0,1,2,3,4,5 studio,dusk
 run "$scene" views hires "$v" 1080 32 0,3 studio
done
build repeat
build repeatC "$lib"
run repeat/Scene.blend views reproduced B 608 16 0 studio
run repeatC/Scene.blend views reproduced C 608 16 0 studio
mkdir reel
for v in base B; do
 scene="$src/Scene.blend"
 if [[ $v == B ]]; then scene=B/Scene.blend; fi
 blender -b --factory-startup --disable-autoexec "$scene" -t 3 --python-exit-code 1 --python-expr 'import bpy;s=bpy.context.scene;s.render.resolution_percentage=60;s.cycles.samples=20;s.cycles.adaptive_min_samples=4;s.cycles.adaptive_threshold=.034;s.cycles.device="CPU";s.render.use_persistent_data=True' -o "$work/reel/$v-####" -F PNG -f 15,95
done
bash "$D/sheets.sh"
python3 "$D/validate.py" "$work" > checks.json
