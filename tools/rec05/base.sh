source ./env
test "$(sha256sum D/rig.npz | cut -d" " -f1)" = 59e56e3f2d8e3babc3514ed07e4d0b48b904d51707d1a8d735fd34358e15c36c
test "$(sha256sum stage.npz | cut -d" " -f1)" = fb20b1a144667e3400882f9e8ed433ad4911b7f180ddd03a7f3db44162b0a7e5
test "$(sha256sum D/mesh.npy|cut -d' ' -f1)" = f148044f79172deb56b0cb7b2a160fc788794cd3946e961944fbe9562050364c
python3 - <<'PY'
import numpy as np
for x in [np.load('D/rig.npz')[k] for k in ['world','cam','local','locations']]+[np.load('D/values.npy'),np.load('stage.npz')['x']]:
 assert len(x)==575 and np.isfinite(x).all()
PY
d=$B/r54b
w=$W/base
bl "$S/Scene.blend" "$d/capture.py" A "$w"
python3 "$d/plan.py" "$w" BCD
bl "$S/Scene.blend" "$d/build_scene.py" "$w/out" "$w/plans" D
bl "$w/out/Scene.blend" "$d/capture.py" C "$w"
