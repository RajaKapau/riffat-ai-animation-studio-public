#!/usr/bin/env bash
set -eu
z=$(realpath "$1")
w=$(realpath -m "$2")
d=$(cd "$(dirname "$0")" && pwd)
o="$d/legacy"
if [[ ! -d "$o" ]];then o="$d/../r54b";fi
export PYTHONPATH="$o:$d${PYTHONPATH:+:$PYTHONPATH}" OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS="${OMP_NUM_THREADS:-2}"
for f in geometry.npz static.json {A,C,D}/{poses.npz,mesh.npy};do test -f "$z/$f";done
mkdir "$w"
mkdir "$w"/{qc,plans,Review}
ln -s "$z"/{geometry.npz,static.json} "$w"
ln -s "$z/C" "$w/A"
ln -s "$z/A" "$w/S"
ln -s "$z/D" "$w/V"
g++ -std=c++17 -fopenmp -O3 -fPIC -shared "$d/project.cpp" -o "$w/project.so"
python "$d/prepare.py" "$w"
python "$d/simulate.py" "$w" BCDE
python "$d/compress.py" "$w" "$o" 64
python "$d/protect.py" "$w"
