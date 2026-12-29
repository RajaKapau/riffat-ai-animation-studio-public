source ./env
w=$W/d1
d=$W/code/r54d1
src=$W/c1/src/C2.blend
mkdir "$w/initial"
cp -al "$S/tex" "$S/waw 2.wav" "$w/fit.npz" "$w/initial/"
bl "$src" "$d/bake_d1.py" "$w/initial"
bl "$w/initial/Master.blend" "$d/evaluate_d1.py" "$w" H1
source ./rasterenv
sed -i "s/for tag in \['H1','H2'\]:/for tag in ['H1']:/" "$d/metrics.py"
python3 "$d/metrics.py" "$w"
mv "$w/fit.npz" "$w/first.npz"
python3 "$d/refine.py" "$w"
unset PYTHONPATH
bl "$src" "$d/bake_d1.py" "$w"
cp -l "$w"/{sight.so,contact.so,fit.npz} "$W/d2/"
bl "$w/Master.blend" "$B/r54d2/capture.py" "$W/d2" A
