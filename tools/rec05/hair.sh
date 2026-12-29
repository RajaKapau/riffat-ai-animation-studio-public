source ./env
d=$B/r54b1
w=$W/hair
mkdir -p "$w"/{qc,plans,Review}
cp -l $W/base/{geometry.npz,static.json} "$w/"
cp -al $W/base/C "$w/A"
cp -al $W/base/A "$w/S"
g++ -std=c++17 -fopenmp -O3 -fPIC -shared "$d/project.cpp" -o "$w/project.so"
export PYTHONPATH=$B/r54b:$d
python3 "$d/prepare.py" "$w"
python3 "$d/simulate.py" "$w" BCDE
python3 "$d/compress.py" "$w" "$B/r54b" 64
python3 "$d/protect.py" "$w"
