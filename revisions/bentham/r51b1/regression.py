"""Compare all calibrated poses with independently evaluated baseline signatures."""
import sys,json,csv
from pathlib import Path
from mathutils.bvhtree import BVHTree
import bpy as b,numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from sizing import levels,set_controls,data,coords,weights
from reference import signature,array

cfg,out,source,*extra=sys.argv[sys.argv.index('--')+1:]
out=Path(out)
p=json.loads(Path(cfg).read_text())
refs=json.loads(Path(source).read_text())
c=p['refinement']
checks=p['checks']
s=b.context.scene
o=s.objects[p['mesh']]
arm=s.objects[p['rig']]
keys=o.data.shape_keys.key_blocks
key=keys[c['key']]
pos,tri,slot,allowed=data(o,c)
local,axes=coords(pos,c)
base=p['size']['baseline']
anchors=levels(p)
n=len(keys)-len(anchors)+1
assert s['bust_size']==base and s['Bounce']==p['controls']['bounce']
sizes=[keys['Atelier • Size '+i] for i in p['size']['anchors']]
changed=np.logical_or.reduce([np.any(array(k.data,'co',3).reshape(-1,3)!=pos,axis=1) for k in sizes])
assert not changed[~allowed].any()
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
def landmark(v):
    return np.cross(v[tri[affected,1]]-v[tri[affected,0]],v[tri[affected,2]]-v[tri[affected,0]])
def evaluate(tag):
    set_controls(s,p,bust_size=tag)
    b.context.view_layer.update()
    e=o.evaluated_get(b.context.evaluated_depsgraph_get())
    assert key.value==s['bust_shape']==1 and s['Bounce']==4
    assert [k.value for k in sizes]==[weights(p,tag)[int(i)] for i in p['size']['anchors']]
    return e
frames=list(map(int,extra)) or range(s.frame_start,s.frame_end+1)
first={}
proof={}
with (out/'motion.csv').open('w',newline='') as file:
    w=csv.writer(file,lineterminator='\n')
    w.writerow('frame size outside_max max_displacement strain_p95 strain_max center_p95 flips panel_skin panel_arms added_skin removed_skin added_arm removed_arm'.split())
    for frame in frames:
        s.frame_set(frame)
        for tag in [base]+[k for k in anchors if k!=base]:
            e=evaluate(tag)
            sig=signature(s,e,arm,keys,n)
            proof[f'{frame}.{tag}']=sig['mesh']
            diff=[k for k,v in refs[str(frame)].items() if sig[k]!=v and (tag==base or k!='mesh')]
            assert not diff,(frame,tag,diff)
            v=array(e.data.vertices,'co',3).reshape(-1,3)
            assert np.isfinite(v).all()
            if tag==base:
                a=v.copy()
                lengths0=lengths(a)
                keep=lengths0>1e-5
                normals=landmark(a)
            delta=np.linalg.norm(v-a,axis=1)
            strain=abs(lengths(v)/np.maximum(lengths0,1e-5)-1)
            flips=int(np.count_nonzero((normals*landmark(v)).sum(1)<0))
            panel_tree,skin_tree,arms_tree=(block(v) for block in blocks)
            contacts=[set(panel_tree.overlap(target)) for target in (skin_tree,arms_tree)]
            if tag==base:
                original=contacts
                if extra and frame in (1,61,325):
                    for pairs,other in zip(original,[skin,arms]):
                        if pairs:
                            for t in (tri[panel][[i for i,j in pairs]],tri[other][[j for i,j in pairs]]):
                                u=local[t.flatten()]
                                print(frame,'range',u.min(0),u.max(0))
            differences=[j for cur,ref in zip(contacts,original) for j in (len(cur-ref),len(ref-cur))]
            if any(differences) and extra:
                print('change',frame,tag,differences,flush=True)
                for cur,ref in zip(contacts,original):
                    for i,j in sorted(cur-ref)[:3]:
                        print(np.round(local[tri[panel][i]].mean(0),4),end=' ')
                print()
            row=[delta[~changed].max(),delta.max(),np.percentile(strain[keep],95),strain[keep].max(),np.percentile(strain[center&keep],95)]
            w.writerow([frame,tag,*[round(float(r),9) for r in row],flips,*map(len,contacts),*differences])
            if frame==frames[0]:first[tag]=v.copy()
        if frame%50==0:print(frame,flush=True)
s.frame_set(frames[0])
for tag,v in first.items():
    e=evaluate(tag)
    assert np.array_equal(v,array(e.data.vertices,'co',3).reshape(-1,3))
(out/'mesh.json').write_text(json.dumps(proof,indent=1)+'\n')
