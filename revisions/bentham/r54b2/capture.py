"""Read back evaluated clothing and guard all protected frames, including turns."""
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).parent))
from studio import *
w=Path(target)
g=dict(np.load(w/'geometry.npz'))
original=json.loads((w/'reference.json').read_text())
assert snapshot==original['static'],[k for k in snapshot if snapshot[k]!=original['static'][k]]
X=np.load(w/'A/mesh.npy','r')
unchanged=np.unique(g['tri'][~np.isin(g['slots'],[7,8])])
hair=np.unique(g['tri'][np.isin(g['slots'],[11,12])])
rot=np.load(w/'approved.npz')['rot']
values=np.load(w/'plans/lining.npz')['values']
for tag in cache[0]:
    start=time.monotonic()
    arm.animation_data.action=b.data.actions['R5.4B.2 • '+tag]
    hashes=[]
    if tag!='A':
        q=dict(np.load(w/'plans'/(tag+'.npz')))
        out=w/tag
        out.mkdir(exist_ok=True)
        Y=np.lib.format.open_memmap(out/'mesh.npy','w+',dtype='f',shape=X.shape)
    h=hashlib.sha256()
    for i in range(575):
        s.frame_set(i+1)
        x,d,a=surface()
        assert a==original['carriers'][i],i
        expected=rot[i].copy()
        if tag=='A':assert d==original['approved'][i]
        else:
            expected[q['ids']]=q['rot'][i]
            Y[i]=x
        assert np.allclose(expected,read(bones,'rotation_quaternion',4).reshape(-1,4),atol=1e-6),i
        assert np.array_equal(x[unchanged],X[i,unchanged]),(i,np.abs(x[unchanged]-X[i,unchanged]).max())
        assert np.allclose(read(keys,'value',1)[157:],0 if tag=='A' else values[:,i],atol=1e-6)
        hashes.append(d)
        h.update(x[hair].tobytes())
        if i%100==0:print(tag,i+1,flush=True)
    if tag!='A':Y.flush()
    record=dict(hashes=hashes,seconds=round(time.monotonic()-start,2),hair=h.hexdigest(),hair_vertices=len(hair),fixed=len(unchanged))
    (w/'qc'/f'{tag}-capture.json').write_text(json.dumps(record))
