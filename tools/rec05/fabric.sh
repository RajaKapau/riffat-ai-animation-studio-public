source ./env
w=$W/fabric
mkdir -p $w/{qc,plans,A}
cp -l base/geometry.npz "$w/"
cp -l hair/E/{mesh.npy,poses.npz} "$w/A/"
mkdir -p hair/out/evidence
python3 - <<'PY'
import numpy as np,json
q=np.load('hair/E/poses.npz')['hashes']
assert len(q)==575
open('hair/out/evidence/basis.json','w').write(json.dumps({'E':q.tolist()}))
PY
d=$W/code/r54b2
bl "$W/hair/out/Scene.blend" "$d/baseline.py" "$w"
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P "$d/lining.py" -- "$w" >lining.log & pid=$!
python3 "$d/solve.py" "$w" D plans
wait "$pid"
bl "$W/hair/out/Scene.blend" "$d/build_scene.py" "$w/out" "$w/plans" D
bl "$w/out/Scene.blend" "$d/capture.py" "$w" D
