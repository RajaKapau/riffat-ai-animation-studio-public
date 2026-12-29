"""Blender BVH over evaluated, world-space cached surfaces. Compare identical triangle IDs."""
import sys,numpy as np,csv,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
cfg,out,*cases=sys.argv[sys.argv.index('--')+1:]
cal=json.loads(Path(cfg).read_text())['checks']
data=np.load(Path(cases[0])/'geometry.npz')
t=data['tri'];slot=data['slots'];base=data['base']
x,y,z=base[t].mean(1).T
panel=cal['fabric']
ids=np.arange(len(base))
def root(i):
    while ids[i]!=i:
        ids[i]=ids[ids[i]]
        i=ids[i]
    return i
for a,b,c in t:
    r=root(a)
    ids[root(b)]=r
    ids[root(c)]=r
labels=np.array([root(i) for i in range(len(ids))])
island=labels[t[:,0]]
def region(name):
    limits=cal['regions'][name]
    keep=np.ones_like(z,dtype=bool)
    for key,bound in limits.items():
        if key=='width':keep&=abs(x)<bound
        elif key=='x_outer':keep&=abs(x)>bound
        elif key=='z_min':keep&=z>bound
        elif key=='z_max':keep&=z<bound
        elif key=='y_max':keep&=y<bound
        else:raise ValueError(key)
    if not keep.any():raise ValueError(name)
    return keep
seed=np.flatnonzero((slot==panel)&region('anchor'))
bodice=island==island[seed[np.argmin(y[seed])]]
masks={
 'bodice':bodice,
 'trim':np.isin(slot,[panel,cal['skirt']])&(~bodice)&region('trim'),
 'skirt':(slot==cal['skirt'])&region('skirt'),
 'leg':(slot==cal['leg'])&region('leg'),
 'panel':(slot==panel)&region('panel'),
 'skin':(slot==cal['skin'])&region('skin'),
 'arm':np.isin(slot,cal['torso'])&region('arm')}
assert all(mask.any() for mask in masks.values())
print({k:int(mask.sum()) for k,mask in masks.items()},flush=True)
def build(mask):
    ix,f=np.unique(t[mask].ravel(),return_inverse=True)
    polygons=f.reshape(-1,3).tolist()
    return lambda v:BVHTree.FromPolygons(v[ix].tolist(),polygons,all_triangles=True)
blocks={k:build(mask) for k,mask in masks.items()}
pairs=[('bodice','trim'),('skirt','leg'),('panel','skin'),('panel','arm')]
meshes=[np.load(Path(d)/'mesh.npy',mmap_mode='r') for d in cases]
with Path(out).open('w') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow(['frame','version']+[a+'_'+b+k for a,b in pairs for k in ['','_new','_lost']])
    for i,poses in enumerate(zip(*meshes,strict=True)):
        for j,v in enumerate(poses):
            trees={k:func(v) for k,func in blocks.items()}
            sets=[set(trees[a].overlap(trees[b])) for a,b in pairs]
            if j==0:ref=sets
            w.writerow([i+1,cases[j]]+[k for u,r in zip(sets,ref) for k in [len(u),len(u-r),len(r-u)]])
        if i%50==0:print(i+1,flush=True)
