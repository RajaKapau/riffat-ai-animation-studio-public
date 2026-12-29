"""Fill only missing preview poses from the audited sweep."""
from pathlib import Path
import json, time, hashlib
import bpy as b
from mathutils import Matrix
D=Path(__file__).resolve().parent
src=D.parents[2]/'validation/phase08/previs.py'
raw=src.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='fc2a34d2abaaa70f4b93bdc2c0f2a9021aedbea742295dec5afed65bae39386c'
exec(compile(raw.split(b'log=[]')[0],str(src),'exec'))
r=json.loads((D/'sweep.json').read_text())
cam.matrix_world=Matrix(r['pose'])
cam.data.ortho_scale=r['scale']
cam.data.dof.use_dof=False
s.render.threads_mode='FIXED'
s.render.resolution_percentage=100
s.render.resolution_x,s.render.resolution_y=216,384
s.cycles.samples=6
s.cycles.use_adaptive_sampling=False
times={}
for f in range(1,121,2):
    name=f'B-216-{f:03}.png'
    if name in r['renders'] and (D/name).exists():
        continue
    s.frame_set(f)
    assert max(abs(cam.matrix_world[i][j]-r['pose'][i][j]) for i in range(4) for j in range(4))<1e-6
    s.render.filepath=str(D/name)
    t=time.monotonic()
    b.ops.render.render(write_still=True)
    times[name]=time.monotonic()-t
(D/'motion.json').write_text(json.dumps(times,indent=1))
