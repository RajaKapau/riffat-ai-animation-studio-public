source ./env
d=$W/code/r54c
w=$W/c
cp -l fabric/D/mesh.npy c/A/
blender -b --factory-startup --disable-autoexec -t 2 --python-exit-code 1 -P "$d/project.py" -- "$w" >project.log & pid=$!
source ./rasterenv
python3 "$d/planning.py" "$w" "$S" "$B/r54c/profiles/edit.json"
python3 - <<'PY'
import json
from pathlib import Path
p=Path('c/timeline.json')
j=json.loads(p.read_text())
j['planning_config_sha256']=j.pop('reference')
j['reference']=None
p.write_text(json.dumps(j))
PY
wait "$pid"
python3 "$d/bake.py" "$w"
mv c/{bake,B,C,D}.npz c/raw/
cp -l base/geometry.npz c/raw/
python3 "$d/guard.py" "$w/raw" "$w"
unset PYTHONPATH
bl "$W/fabric/out/Scene.blend" "$d/edit.py" "$w"
