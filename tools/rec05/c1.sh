source ./env
w=$W/c1
c=$W/c
d=$W/code/r54c1
python3 stagecheck.py c1
cp -l c/timeline.json c1/
cp -l d1/{sight,contact}.so base/mesh.so c1/
mkdir -p c/handles
python3 - <<'PY'
from pathlib import Path
p=Path("code/r54c1/capture.py")
s=p.read_text().replace('for i in range(1,576):','timeline=json.loads((w/"timeline.json").read_text())["mapping"]\nfor i in range(1,576):').replace(' s.frame_set(i)',''' s.frame_set(i)
 if timeline[i-1]!=int(timeline[i-1]):
    ev=mesh.evaluated_get(b.context.evaluated_depsgraph_get())
    a=np.empty(len(ev.data.vertices)*3,'f')
    ev.data.vertices.foreach_get('co',a)
    m=np.asarray(ev.matrix_world,dtype='f')
    x=a.reshape(-1,3)@m[:3,:3].T+m[:3,3]
    assert np.isfinite(x).all()
    np.save(w.parent/'c'/'handles'/f'{i}.npy',x)''')
p.write_text(s)
PY
bl "$c/Scene.blend" "$d/capture.py" "$w"
source ./rasterenv
sed -i "s/for tag in 'ABCD':/for tag in 'BC':/" "$d/plan.py"
python3 "$d/plan.py" "$w" "$c"
mv "$w/C.npz" "$w/src/C.npz"
python3 "$B/r54c2/reflect.py" "$w" "$c"
