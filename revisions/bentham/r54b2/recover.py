"""Recreate the private input cache from a distribution. Destination must be new."""
from pathlib import Path
import sys,shutil
sys.path.insert(0,str(Path(__file__).parent))
from studio import *
w=Path(target)
e=src.parent/'evidence'
expected=json.loads((e/'basis.json').read_text())
assert snapshot==expected['static']
w.mkdir()
for n in ('qc','A','plans'):(w/n).mkdir()
shutil.copy2(e/'geometry.npz',w/'geometry.npz')
g=dict(np.load(w/'geometry.npz'))
assert [p.name for p in bones]==g['names'].tolist()
assert np.array_equal(read(me.vertices,'co',3).reshape(-1,3),g['base'])
arm.animation_data.action=b.data.actions['R5.4B.2 • A']
rot=[];roots=[];mats=[]
X=np.lib.format.open_memmap(w/'A/mesh.npy','w+',dtype='f',shape=(575,len(me.vertices),3))
for i in range(575):
    s.frame_set(i+1)
    x,d,a=surface()
    assert d==expected['approved'][i] and a==expected['carriers'][i]
    rot.append(read(bones,'rotation_quaternion',4).reshape(-1,4))
    roots.append(np.array(arm.matrix_world))
    mats.append(pose())
    X[i]=x
X.flush()
np.savez(w/'approved.npz',rot=rot,root=roots)
np.savez(w/'A/poses.npz',mats=mats)
(w/'reference.json').write_text(json.dumps(expected))
