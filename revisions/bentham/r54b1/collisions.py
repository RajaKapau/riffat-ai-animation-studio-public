"""Blender BVH over evaluated, world-space cached surfaces. Compare identical triangle IDs."""
import sys,numpy as np,csv,json
from pathlib import Path
from mathutils.bvhtree import BVHTree
cfg,out,*cases=sys.argv[sys.argv.index('--')+1:]
sys.path.insert(0,str(Path(__file__).parent))
from visibility import exposed
inspect='--inspect' in cases
if inspect:cases.remove('--inspect')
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
def build(mask):
    ix,f=np.unique(t[mask].ravel(),return_inverse=True)
    polygons=f.reshape(-1,3).tolist()
    return lambda v:BVHTree.FromPolygons(v[ix].tolist(),polygons,all_triangles=True)
pairs=[('bodice','trim'),('skirt','leg'),('panel','skin'),('panel','arm')]
# Extend the R5.2 region audit with loose ribbon, hair, and a local crossing-depth proxy.
rig=np.load(Path(out)/'geometry.npz')
vi,gi,wt=rig['weights'].T
in_belt=np.char.startswith(rig['names'],cal['ribbon_prefix'])
belt=np.bincount(vi.astype(int),weights=wt*in_belt[gi.astype(int)],minlength=len(base))
strip=belt[t].mean(1)>cal['ribbon_min']
masks.update(ribbon=strip&(y>cal['exclude_root']),upper=(~strip)&np.isin(slot,cal['torso'])&(z<cal['torso_hi']),
             hair=np.isin(slot,cal['hair']),face=slot==cal['face'])
pairs += [('hair','face'),('ribbon','upper')]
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
pairs += [('hair','eye'),('hair','neck'),('fringe','bob'),('tabs','torso'),('loose','armBack')]
assert all(m.any() for m in masks.values())
blocks={k:build(mask) for k,mask in masks.items()}
groups={k:np.flatnonzero(mask) for k,mask in masks.items()}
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
    shots={}; chosen={1,13,17,21,22,29,30,32,53,68,69,71,75,82,83,84,86,87,94,95,127,207,209,210,211,214,242,316,324,333,339,343,344,346,350,458,464,468,501,517,575}

    visible=[]
    for frame,v in enumerate(data,1):
        facehits=[0,0,0,0,0]
        if inspect:
            if frame not in chosen:continue
            shots[frame]={}
            surface=BVHTree.FromPolygons(v.tolist(),t.tolist(),all_triangles=True)
        trees={k:func(v) for k,func in blocks.items()}
        for a,b in pairs:
            matches=trees[a].overlap(trees[b])
            if len(matches):
                i,j=np.asarray(matches).T
                g,h=groups[a][i],groups[b][j]
                p,q=v[t[g]],v[t[h]]
                mm=1000*np.minimum(cross_depth(p,q),cross_depth(q,p))
                if (a,b)==('hair','face') and not inspect:
                    # Conservative screen test: any body occlusion can only
                    # further reduce this estimate of unblocked crossings.
                    facehits=exposed((trees['hair'],trees['face']),v,t,g,h,mm)
                if inspect:
                    shots[frame][a+'_'+b]=exposed(surface,v,t,g,h,mm)
                vals=[len(mm),float(mm.max()),float(mm.sum()),int((mm>1.).sum())]
            else:vals=[0,0.,0.,0]
            seen[a+'_'+b].append(vals)
        visible.append(facehits)
        if frame%100==1:print(case,frame,flush=True)
    if inspect:
        (Path(out)/'qc'/(case+'-exposure.json')).write_text(json.dumps(shots,indent=2)+'\n')
        continue
    np.savez(dest/(case+'-contacts.npz'),**seen)
    np.savetxt(dest/(case+'-visible.csv'),np.c_[np.arange(1,576),visible],delimiter=',',fmt=['%d']*5+['%.4f'],header='frame,pairs,found,unblocked,unblocked_over1,max_proxy_mm',comments='')
    for k,rows in seen.items():
        m=np.array(rows)
        print(case,k,int(m[:,0].sum()),round(m[:,1].max(),3),int(m[:,3].sum()),int(m[:,0].argmax()+1))
