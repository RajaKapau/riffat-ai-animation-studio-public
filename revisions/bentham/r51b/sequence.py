"""Measure the same evaluated poses with every setting. Never save scene changes."""
import sys,json,hashlib,csv
from pathlib import Path
from mathutils.bvhtree import BVHTree
import bpy as b,numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from refine import data,coords,region
cfg,out=map(Path,sys.argv[sys.argv.index('--')+1:])
p=json.loads(cfg.read_text())
c=p['refinement']
checks=p['checks']
s=b.context.scene
o=s.objects[p['mesh']]
arm=s.objects[p['rig']]
keys=o.data.shape_keys.key_blocks
key=keys[c['key']]
pos,tri,slot,allowed=data(o,c)
local,axes=coords(pos,c)
band=region(local,c['band']) & allowed
upper=region(local,c['upper']) & allowed
changed=np.any(np.array([v.co[:] for v in key.data])!=pos,axis=1)
assert not changed[band].any() and band.any() and upper.any()
x,f,h=local[tri].mean(1).T
low,front,width=checks['panel_limits']
lo,hi=checks['skin_limits']
panel=(slot==checks['panel'])&(h>low)&(f>front)&(abs(x)<width)
skin=(slot==checks['skin'])&(h>lo)&(h<hi)
arms=np.isin(slot,checks['arms'])&(abs(x)>checks['arm_start'])
affected=changed[tri].any(1)
def part(mask):
    ids,faces=np.unique(tri[mask].ravel(),return_inverse=True)
    t=faces.reshape(-1,3).tolist()
    return lambda v: BVHTree.FromPolygons(v[ids].tolist(),t,all_triangles=True)
blocks=[part(m) for m in (panel,skin,arms)]
edges=np.unique(np.sort(np.vstack([tri[affected][:,[i,(i+1)%3]] for i in range(3)]),axis=1),axis=0)
center=np.max(abs(local[edges,0]),axis=1)<checks['trim_width']
def lengths(v):return np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)
def snap(items,field,n):
    v=np.empty(n*len(items),'f')
    items.foreach_get(field,v)
    return v
def nrm(x):return np.linalg.norm(x,axis=-1)
def landmark(v):
    return np.cross(v[tri[affected,1]]-v[tri[affected,0]],v[tri[affected,2]]-v[tri[affected,0]])
hashes={k:hashlib.sha256() for k in ['geometry','bones','camera','expressions']}
first={}
with (out/'motion.csv').open('w',newline='') as file:
    w=csv.writer(file,lineterminator='\n')
    w.writerow('frame variant boundary_max outside_max upper_mean max_displacement strain_p95 strain_max center_p95 flips panel_skin panel_arms added_skin removed_skin added_arm removed_arm'.split())
    for frame in range(s.frame_start,s.frame_end+1):
        s.frame_set(frame)
        for tag,value in c['levels'].items():
            key.value=value
            b.context.view_layer.update()
            e=o.evaluated_get(b.context.evaluated_depsgraph_get())
            v=snap(e.data.vertices,'co',3).reshape(-1,3)
            assert np.isfinite(v).all() and abs(key.value-value)<1e-6
            if tag=='A':
                a=v.copy()
                lengths0=lengths(a)
                keep=lengths0>1e-5
                normals=landmark(a)
                hashes['geometry'].update(a)
                hashes['geometry'].update(np.asarray(e.matrix_world,dtype='f'))
                hashes['bones'].update(snap(arm.pose.bones,'matrix',16))
                hashes['camera'].update(np.asarray(s.camera.matrix_world,dtype='f'))
                hashes['camera'].update(np.asarray([s.camera.data.lens],dtype='f'))
                hashes['expressions'].update(snap(keys,'value',1)[:-1])
            delta=nrm(v-a)
            strain=abs(lengths(v)/np.maximum(lengths0,1e-5)-1)
            flips=int(np.count_nonzero((normals*landmark(v)).sum(1)<0))
            panel_tree,skin_tree,arms_tree=(block(v) for block in blocks)
            contacts=[set(panel_tree.overlap(target)) for target in (skin_tree,arms_tree)]
            if tag=='A':base=contacts
            differences=[n for cur,ref in zip(contacts,base) for n in (len(cur-ref),len(ref-cur))]
            row=[delta[band].max(),delta[~changed].max(),delta[upper].mean(),delta.max(),
                 np.percentile(strain[keep],95),strain[keep].max(),np.percentile(strain[center&keep],95)]
            w.writerow([frame,tag,*[round(float(r),9) for r in row],flips,*map(len,contacts),*differences])
            if frame==1:first[tag]=v.copy()
        if frame%25==0:print(frame,flush=True)
s.frame_set(1)
for tag,v in first.items():
    key.value=c['levels'][tag]
    b.context.view_layer.update()
    e=o.evaluated_get(b.context.evaluated_depsgraph_get())
    assert np.array_equal(v,snap(e.data.vertices,'co',3).reshape(-1,3))
result={k+'_575':h.hexdigest() for k,h in hashes.items()}
(out/'hashes.json').write_text(json.dumps(result,indent=2)+'\n')
print(result)
