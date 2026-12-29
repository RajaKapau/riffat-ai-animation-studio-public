#!/usr/bin/env bash
# Actual source and captured arrays must stay outside Git.
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
baseline="$(realpath "$1")"
work="$(realpath -m "$2")"
mkdir "$work"
mkdir "$work/qc"
run_scene() {
    file="$1"
    script="$2"
    shift 2
    blender -b --factory-startup --disable-autoexec "$file" -t 3 --python-exit-code 1 -P "$here/$script.py" -- "$@"
}
run_scene "$baseline" capture A "$work"
python3 "$here/plan.py" "$work" BCD
run_scene "$baseline" build_scene "$work/out" "$work/plans" D
mkdir "$work/out/evidence"
cp "$here/evidence/basis.json" "$work/out/evidence/"
for tag in B C D; do
    run_scene "$work/out/Scene.blend" capture "$tag" "$work"
done
for flags in "A B C D" "--inspect A C D"; do
    blender -b --factory-startup --disable-autoexec -t 1 --python-exit-code 1 -P "$here/contact.py" -- "$here/profiles/bentham.json" "$work" $flags
done
cp "$here/evidence/study.npy" "$work/"
cp "$work/solve.json" "$work/qc/"
python3 "$here/audit.py" "$work" ABCD
python3 "$here/response_qc.py" "$work"
python3 "$here/fabric.py" "$work"
run_scene "$work/out/Scene.blend" verify "$work/qc/verify.json"
python3 "$here/test_capture.py" "$work/qc"
