source ./env
w=$W/d1
mkdir -p $w/{review,qc}
cp -al $S/tex "$S/waw 2.wav" base/geometry.npz "$w/"
g++ -O3 -fopenmp -fPIC -shared $B/r54c1/sight.cpp -o "$w/sight.so"
g++ -O3 -fopenmp -fPIC -shared $B/r54c/contact.cpp -o "$w/contact.so"
bl "$W/fabric/out/Scene.blend" "$B/r54d1/capture_source.py" "$w"
source ./rasterenv
python3 "$B/r54d1/solve.py" "$w"
