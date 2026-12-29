#!/usr/bin/env bash
# Fresh private reconstruction from a verified R53 D. Never run from the uploaded package.
set -euo pipefail
umask 077
here=$(cd "$(dirname "$0")" && pwd)
export R=$(cd "$here/../.." && pwd)
export B="$R/revisions/bentham" S="$R/output/storage/recovery/r53/extracted"
export W="$R/output/storage/recovery/${1:-run}"
[[ "${1:-run}" =~ ^[a-zA-Z0-9_-]+$ ]]
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 PYTHONDONTWRITEBYTECODE=1 MESA_SHADER_CACHE_DISABLE=true
cd "$R"
python3 tools/storage.py --dry-run --required-bytes 25000000000 >output/rec05-preflight.json
test -s "$S/Scene.blend"
test ! -e "$R/output/REC05"
mkdir "$W"
cp "$here"/{*.sh,*.py,env,rasterenv} "$W/"
cd "$W"
source ./env
source ./rasterenv
python3 -c 'import cv2,moderngl,numpy,scipy,PIL'
unset PYTHONPATH
mkdir code
cp -r "$B"/r54{,a,b,b1,b2,c,c1,c2,d1,d2} code/
stage(){
  echo "Running $1"
  (time bash "$1.sh") >"$1.log" 2>&1
}
stage gate
stage base
bl "$W/base/out/Scene.blend" "$W/bind.py" r54b1 >bind1.log
stage hair
stage makehair
stage evaluate
python3 raster_setup.py
g++ -O3 -shared -fPIC "$B/r54c1/mesh.cpp" -o base/mesh.so
(source ./rasterenv; python3 sample.py base "$S" hair.jpg base/C/mesh.npy hair/E/mesh.npy)
bl "$W/hair/out/Scene.blend" "$W/bind.py" r54b2 >bind2.log
sed -i "s/for i,tag in enumerate('ABCD'):/for i,tag in enumerate('AD'):/" code/r54b2/build_scene.py
stage fabric
stage source
mkdir -p c/{A,qc,raw} c1/{qc,src} d2/{qc,review}
for folder in c c1/src d2; do cp -al "$S/tex" "$S/waw 2.wav" base/geometry.npz "$folder/"; done
cp -l base/geometry.npz c1/
bl "$W/fabric/out/Scene.blend" "$W/mat.py" "$W/c" >mat.log
python3 stagecheck.py c
stage C
stage c1
stage c2
stage checkc
stage d1
stage d2
stage visual
stage deliver
stage qc
stage publish_local
python3 evidence.py
