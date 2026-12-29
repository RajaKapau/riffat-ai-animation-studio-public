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
# Extend the R5.2 region audit with loose ribbon, hair, and a local crossing-depth proxy.
rig=np.load(Path(out)/'data.npz')
vi,gi,wt=rig['weights'].T
in_belt=np.char.startswith(rig['names'],cal['ribbon_prefix'])
belt=np.bincount(vi.astype(int),weights=wt*in_belt[gi.astype(int)],minlength=len(base))
strip=belt[t].mean(1)>cal['ribbon_min']
masks.update(ribbon=strip&(y>cal['exclude_root']),upper=(~strip)&np.isin(slot,cal['torso'])&(z<cal['torso_hi']),
             hair=np.isin(slot,cal['hair']),face=slot==cal['face'])
pairs += [('hair','face'),('ribbon','upper')]
blocks={k:build(mask) for k,mask in masks.items()}
groups={k:np.flatnonzero(mask) for k,mask in masks.items()}
def cross_depth(a,b):
    # Signed projections from a to b's plane. Use the shallower side of each cut.
    n=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0])
    n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
    h=np.einsum('ijk,ik->ij',a-b[:,:1],n)
    return np.maximum(0,np.minimum(-h.min(1),h.max(1)))
for case in cases:
    path=Path(case)
    data=np.load(path/'mesh.npy',mmap_mode='r')
    seen={a+'_'+b:[] for a,b in pairs}
    for frame,v in enumerate(data,1):
        trees={k:func(v) for k,func in blocks.items()}
        for a,b in pairs:
            matches=trees[a].overlap(trees[b])
            if not matches:continue
            i,j=np.asarray(matches).T
            g,h=groups[a][i],groups[b][j]
            p,q=v[t[g]],v[t[h]]
            mm=1000*np.minimum(cross_depth(p,q),cross_depth(q,p))
            seen[a+'_'+b].append(np.c_[np.full(len(i),frame),g,h,mm])
        if frame%100==1:print(case,frame,flush=True)
    np.savez(path/'contacts.npz',**{a:np.concatenate(v) if v else np.empty((0,4)) for a,v in seen.items()})
