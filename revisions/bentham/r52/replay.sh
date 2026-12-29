#!/usr/bin/env bash
# Reproduce motion work and clips in a NEW private directory outside this checkout.
set -euo pipefail
d=$(cd "$(dirname "$0")" && pwd)
source_dir=$(cd "$1" && pwd)
work=$(realpath -m "$2")
repo=$(cd "$d/../../.." && pwd)
case "$work/" in "$repo/"*|"$source_dir/"*) echo "Use a separate private directory" >&2; exit 1;; esac
: "${OIDN:?Set OIDN to the path of oidnDenoise 2.5.1}"
test -x "$OIDN"
test -f "$source_dir/Scene.blend"
test -f "$d/../r51c/render.py"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
mkdir "$work"
cd "$work"
mkdir evidence
function evaluate_scene() {
  local target=$1 script=$2
  shift 2
  blender -b --factory-startup --disable-autoexec "$target/Scene.blend" -t 4 --python-exit-code 1 -P "$d/$script.py" -- "$@"
}
evaluate_scene "$source_dir" verify evidence/source.json
evaluate_scene "$source_dir" capture . A
python3 "$d/prepare.py" A plans
for v in B C D; do
  key=Soft$v
  stage=stage-$key
  if [[ $v == D ]]; then key=D; stage=Candidate; fi
  evaluate_scene "$source_dir" build_scene "$work/$stage" "$v" "$work/plans"
  evaluate_scene "$stage" capture . "$key"
done
evaluate_scene Candidate verify evidence/check.json "$work"
python3 "$d/metrics.py" . evidence A B=SoftB C=SoftC D
blender -b --factory-startup --disable-autoexec -t 4 --python-exit-code 1 -P "$d/contacts.py" -- "$d/profiles/bentham.json" evidence/contacts.csv A SoftB SoftC D
frames=$(seq -s , 81 158),$(seq -s , 211 254)
for tag in A SoftB SoftC D;do
  python3 "$d/viewport.py" "$tag" "$source_dir" front,side all
  python3 "$d/viewport.py" "$tag" "$source_dir" quarter,rear "$frames"
done
for mode in full front side quarter rear slow;do python3 "$d/compare.py" . Review "$mode";done
bash "$d/production.sh" "$source_dir"
python3 "$d/video_qc.py" Review evidence/videos.json
