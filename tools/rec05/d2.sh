source ./env
w=$W/d2
d=$B/r54d2
source ./rasterenv
python3 - <<'PY'
import numpy as np
x=np.load('d1/H1.npy','r');a=np.load('d2/A.npy','r')
print('max H1 optics-only position change',max(abs(i-j).max() for i,j in zip(x,a,strict=True)))
assert np.array_equal(x,a)
PY
python3 "$d/audit.py" "$w"
python3 "$d/framing.py" "$w" "$W/d1/H1-native.npz" "$W/d1/source.npz" >framing.log & f=$!
python3 "$d/experiment.py" "$w"
python3 "$d/verify_bake.py" "$w"
wait "$f"
python3 "$d/h1.py" "$w"
python3 "$d/h1_seam.py" "$w"
python3 "$d/h1_qc.py" "$w" >h1qc.log & h=$!
python3 "$d/h1_visibility.py" "$w" >h1vis.log
wait "$h"
python3 "$d/h1_test.py" "$w"
unset PYTHONPATH
bl "$W/d1/Master.blend" "$d/build_d2.py" "$w"
bl "$w/Scene.blend" "$d/capture.py" "$w" Release
source ./rasterenv
python3 "$d/native_qc.py" "$w"
