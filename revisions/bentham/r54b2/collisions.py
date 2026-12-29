"""Blender BVH over evaluated, world-space cached surfaces. Compare identical triangle IDs."""
import sys,numpy as np,csv,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
cfg,out,*cases=sys.argv[sys.argv.index('--')+1:]
sys.path.insert(0,str(Path(__file__).parent))
cal=json.loads(Path(cfg).read_text())['checks']
data=np.load(Path(out)/'geometry.npz')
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
rig=np.load(Path(out)/'geometry.npz')
vi,gi,wt=rig['weights'].T
in_belt=np.char.startswith(rig['names'],cal['ribbon_prefix'])
belt=np.bincount(vi.astype(int),weights=wt*in_belt[gi.astype(int)],minlength=len(base))
strip=belt[t].mean(1)>cal['ribbon_min']
masks.update(ribbon=strip&(y>cal['exclude_root']),upper=(~strip)&np.isin(slot,cal['torso'])&(z<cal['torso_hi']),
             hair=np.isin(slot,cal['hair']),face=slot==cal['face'])

# Distinct loose regions, excluding the attachments and same-layer neighbours.
def influence(names):
    match=np.char.startswith(rig['names'],names)
    w=np.bincount(vi.astype(int),weights=wt*match[gi.astype(int)],minlength=len(base))
    return w[t].mean(1)
masks.update(eye=np.isin(slot,[1,2,3,4,5]),neck=np.isin(slot,[6,7,8])&(z>1.34),
             fringe=slot==12,bob=slot==11,
             tabs=(influence('dyn_belt_a')>.5),torso=(slot==6)&(z>1.1),
             loose=(influence('dyn_belt_b')>.72)&(y>.092),
             armBack=(slot==7)&(abs(x)>.18)&(z>1.16))


pairs=[('skirt','leg'),('ribbon','upper'),('ribbon','hair'),('tabs','torso'),('loose','armBack'),('panel','skin'),('bodice','trim')]
for j,part in enumerate(json.loads((Path(__file__).parent/'profiles/bentham.json').read_text())['lining']):
    a,b=part['inner'];u,v=part['outer']
    r,s='inside'+str(j),'outside'+str(j)
    f=np.sum(((base[t].mean(1)*1000-part['center'])/part['width'])**2,axis=1)
    masks[r]=(np.exp(-.5*f)>.21)&np.isin(np.arange(len(t)),np.arange(a,b+1))
    masks[s]=np.isin(np.arange(len(t)),np.arange(u,v+1))
    pairs.append((r,s))
masks={k:masks[k] for pair in pairs for k in pair}
assert all(m.any() for m in masks.values())
groups={k:t[mask] for k,mask in masks.items()}
def overlap(v,i,j):
    # Conservative broad phase: cull only triangles separated along a world axis.
    def prune(src,refs):
        pts=v[refs.ravel()]
        lo=pts.min(0)-1e-5
        hi=pts.max(0)+1e-5
        p,q,r=(v[u] for u in src.T)
        inside=(np.minimum(np.minimum(p,q),r)<=hi)&(np.maximum(np.maximum(p,q),r)>=lo)
        return src[inside[:,0]&inside[:,1]&inside[:,2]]
    if len(j)<len(i):i,j=j,i
    j=prune(j,i)
    if not len(j):return None
    i=prune(i,j)
    if not len(i):return None
    def tree(tris):
        keys,index=np.unique(tris.ravel(),return_inverse=True)
        return BVHTree.FromPolygons(v[keys].tolist(),index.reshape(-1,3).tolist(),all_triangles=True)
    matches=tree(i).overlap(tree(j))
    if not matches:return None
    a,b=np.array(matches).T
    return v[i[a]],v[j[b]]
def cross_depth(a,b):
    # Signed projections from a to b's plane. Use the shallower side of each cut.
    n=np.cross(b[:,1]-b[:,0],b[:,2]-b[:,0])
    n/=np.maximum(np.linalg.norm(n,axis=1,keepdims=True),1e-12)
    h=np.einsum('ijk,ik->ij',a-b[:,:1],n)
    return np.maximum(0,np.minimum(-h.min(1),h.max(1)))
for case in cases:
    path=Path(out)/case
    dest=Path(out)/'qc'
    data=np.load(path/'mesh.npy',mmap_mode='r')
    seen={a+'_'+b:[] for a,b in pairs}
    for frame,v in enumerate(data,1):
        for a,b in pairs:
            result=overlap(v,groups[a],groups[b])
            if result is not None:
                p,q=result
                mm=1000*np.minimum(cross_depth(p,q),cross_depth(q,p))
                vals=[len(mm),float(mm.max()),float(mm.sum()),int((mm>1.).sum())]
            else:vals=[0,0.,0.,0]
            seen[a+'_'+b].append(vals)
        if frame%100==1:print(case,frame,flush=True)
    np.savez(dest/(case+'-contacts.npz'),**seen)
    for k,rows in seen.items():
        m=np.array(rows)
        print(case,k,int(m[:,0].sum()),round(m[:,1].max(),3),int(m[:,3].sum()),int(m[:,0].argmax()+1))
