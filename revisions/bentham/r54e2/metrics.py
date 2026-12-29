"""Inspect the inherited peak at native sample indices. No physics solve."""
from pathlib import Path
import numpy as np,json,sys,hashlib
from direction import project
d,y=map(Path,sys.argv[1:3])
w=y.parent/'R5.4E.1'
o=y.parent/'R5.4D.4'
g=np.load(d/'geometry.npz')
t=g['tri']
ids=np.load(w/'bounce.npz')['ids']
t=t[np.isin(t,ids).any(1)]
edges=np.unique(np.sort(np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[2,0]]]),1),axis=0)
i,j=edges.T
ref=np.load(o/'G.npy','r');x=np.load(w/'G30.npy','r')
cam=np.load(d/'Release-native.npz')['cams']
def lengths(v):return np.linalg.norm(v[i]-v[j],axis=1)
ok=np.minimum.reduce([lengths(v) for v in ref])>.001
audit=np.load(w/'audit-G30.npz')
visible=np.flatnonzero(audit['arm'][:,3]>0)+1
rows=[]
for f in range(348,355):
    a,b=ref[f-1],x[f-1]
    strain=np.abs(lengths(b)[ok]/lengths(a)[ok]-1)*100
    edge=edges[ok][strain.argmax()]
    uv=project(b[edge],cam[f-1])[:,:2]*1920
    rows.append(dict(frame=f,peak_pct=float(strain.max()),p99_pct=float(np.percentile(strain,99)),
             vertices=edge.tolist(),pixel_extent=float(np.linalg.norm(uv[0]-uv[1])),
             arm_visible_cm2=float(audit['arm'][f-1,3])))
assert abs(rows[3]['peak_pct']-28.608)<.01 and len(visible)==28
a=json.loads((y/'audit.json').read_text())
assert len(a['materials'])==15 and len(a['images'])==27
assets={}
for name,(rel,size,space) in a['images'].items():
    p=d/rel[2:]
    assert p.is_file() and all(size)
    assets[name]=dict(size=size,space=space,sha256=hashlib.sha256(p.read_bytes()).hexdigest())
report=dict(view=a['view'],lighting=a['lighting'],textures=assets,visible_arm=visible.tolist(),
            strain=rows,materials={m:len(v) for m,v in a['materials'].items()})
(y/'technical.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print(rows[3])
