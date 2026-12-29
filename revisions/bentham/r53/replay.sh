#!/usr/bin/env bash
# Reproduce privately from the approved source. All computations stay on the CPU.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
repo=$(realpath "$here/../../..")
base=$(realpath "$1")
work=$(realpath -m "$2")
case "$work/" in "$repo/"*|"$base/"*) echo 'Choose a private work directory outside the repo and source.' >&2;exit 1;;esac
test -f "$base/Scene.blend"
mkdir "$work"
cd "$work"
mkdir evidence Review
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
function evaluate_blend() {
    local path=$1 name=$2
    shift 2
    blender -b --factory-startup --disable-autoexec "$path/Scene.blend" -t 4 --python-exit-code 1 -P "$here/$name.py" -- "$@"
}
function offline_audit() {
    local name=$1
    shift
    blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P "$here/$name.py" -- "$@"
}
profile="$here/profiles/bentham.json"
evaluate_blend "$base" sample raw "$profile"
evaluate_blend "$base" capture source A
offline_audit contact "$profile" raw A
python3 "$here/prepare.py" . preliminary
python3 "$here/guard.py" . preliminary plans
evaluate_blend "$base" build_scene "$work/package" "$work/plans"
evaluate_blend package capture B VB
evaluate_blend package capture C VC
evaluate_blend package capture D D
offline_audit contact "$profile" raw VB VC D
evaluate_blend package matched .
evaluate_blend package verify evidence/verify.json "$work"
python3 "$here/qc.py" . evidence
python3 "$here/fabric.py" . evidence/temporal.json
offline_audit exposure . evidence/exposure.json
offline_audit shoulder . evidence/shoulder.json
if [[ ${3:-audit} == movies ]];then bash "$here/preview.sh";fi
