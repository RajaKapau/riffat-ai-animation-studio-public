"""Capture the exact E Action before introducing clothing variants."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).parent))
from studio import *
require_source()
w=Path(target)
g=dict(np.load(w/'geometry.npz'))
assert [p.name for p in bones]==g['names'].tolist()
assert np.array_equal(read(me.vertices,'co',3).reshape(-1,3),g['base'])
mat=np.load(w/'A/poses.npz')['mats']
X=np.load(w/'A/mesh.npy','r')
proof=json.loads((src.parent/'evidence/basis.json').read_text())['E']
rot=[]; roots=[]; carriers=[]
for f in range(575):
    s.frame_set(f+1)
    x,dig,other=surface()
    assert dig==proof[f] and np.array_equal(X[f],x) and np.array_equal(pose(),mat[f]),f
    rot.append(read(bones,'rotation_quaternion',4).reshape(-1,4))
    roots.append(np.array(arm.matrix_world))
    carriers.append(other)
    if f%100==0:print('check',f+1,flush=True)
np.savez(w/'approved.npz',rot=rot,root=roots)
(w/'reference.json').write_text(json.dumps(dict(approved=proof,static=snapshot,carriers=carriers,matched=575,materials=[m.name for m in me.materials],modifiers=[m.type for m in mesh.modifiers]),ensure_ascii=False))
