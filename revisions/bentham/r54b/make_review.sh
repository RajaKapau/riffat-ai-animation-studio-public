#!/usr/bin/env bash
# Use a private, disposable working folder with captures already prepared.
set -eu
here="$(cd "$(dirname "$0")" && pwd)"
work="$(realpath "$1")"
scene="$(realpath "$2")"
reference="$(realpath "$3")"
: "${OIDN:?Set OIDN to oidnDenoise}"
cd "$work"
mkdir -p detail stills Review/Cycles
for tag in A B C D; do
    python3 "$here/preview.py" "$work" "$scene" "$tag" front 1-53
    python3 "$here/preview.py" "$work" "$scene" "$tag" front,ribbon 87-173
    if [[ "$tag" == A || "$tag" == D ]]; then
        python3 "$here/preview.py" "$work" "$scene" "$tag" wide 1-575
        python3 "$here/preview.py" "$work" "$scene" "$tag" profile,back 1-53
        python3 "$here/preview.py" "$work" "$scene" "$tag" back,belt 215-257
        python3 "$here/preview.py" "$work" "$scene" "$tag" cuff,rim 87-135
    fi
done
render_proofs() {
    blender -b --factory-startup --disable-autoexec "$scene/Scene.blend" -t 4 --python-exit-code 1 -P "$here/sample.py" -- "$@"
}
render_proofs "$work/stills" AD 21/face 53/face 83/face 95/bow
render_proofs "$work/detail" AD $(seq -f '%g/detail' 11 54)
OIDN="$OIDN" bash "$here/soften.sh" stills/*.png detail/*.png
cp soft/stills/*.png Review/Cycles/
python3 "$here/review.py" "$work" "$scene" "$reference"
python3 "$here/video_qc.py" Review qc "$scene/waw 2.wav"
