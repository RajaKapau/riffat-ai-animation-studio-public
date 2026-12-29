"""Additional tests for panel vs trim, jacket, and other garment components."""
import json,sys,csv
from pathlib import Path
import numpy as np
import bpy as b
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).parent))
from sizing import data,coords,set_controls,levels
from r51b1.reference import array
from collections import Counter
cfg,out=map(Path,sys.argv[sys.argv.index('--')+1:])
p=json.loads(cfg.read_text())
s=b.context.scene
o=s.objects[p['mesh']]
v,t,slot,_=data(o,p['refinement'])
local,_=coords(v,p['refinement'])
checks=p['checks']
x,d,z=local[t].mean(1).T
eligible=(slot==checks['panel'])&(z>1.31)&(z<1.37)&(abs(x)<.1)
# Use the continuous cloth island containing the foremost triangle of the chest panel.
seed=np.flatnonzero(eligible)[np.argmax(d[eligible])]
labels=np.arange(len(v))
for edge in o.data.edges:
    a,j=edge.vertices
    while labels[a]!=a:a=labels[a]
    while labels[j]!=j:j=labels[j]
    if a!=j:labels[j]=a
while not np.array_equal(labels,labels[labels]):labels=labels[labels]
island=labels[t[:,0]]
panel=island==island[seed]
others=np.isin(slot,p['refinement']['mask'][1:])&(~panel)&(abs(x)<.16)&(d>.02)&(z>1.22)&(z<1.48)
def tree(mask):
    ids,faces=np.unique(t[mask].ravel(),return_inverse=True)
    sub=faces.reshape(-1,3).tolist()
    return lambda a: BVHTree.FromPolygons(a[ids].tolist(),sub,all_triangles=True)
first,second=tree(panel),tree(others)
print('faces',panel.sum(),others.sum(),flush=True)
# Tabulate new pairs by position on the approved island and identify persistent component changes.
buckets= {k:Counter() for k in levels(p)}
freq={k:Counter() for k in levels(p)}
cx,cd,cz=local[t[panel]].mean(1).T
zones=np.select([cz<1.303,cz>=1.383,abs(cx)<=.023,abs(cx)>.080],
                ['lower','neckline','center','outer'],'middle')
with out.open('w',newline='') as file:
    w=csv.writer(file,lineterminator='\n')
    w.writerow('frame size overlap_pairs components new_components lost_components changed_pairs_added changed_pairs_lost'.split())
    for f in range(s.frame_start,s.frame_end+1):
        s.frame_set(f)
        for k in levels(p):
            set_controls(s,p,bust_size=k)
            b.context.view_layer.update()
            obj=o.evaluated_get(b.context.evaluated_depsgraph_get())
            co=array(obj.data.vertices,'co',3).reshape(-1,3)
            pairs=set(first(co).overlap(second(co)))
            parts=set() if not pairs else set(island[others][[j for i,j in pairs]])
            if k==5:old=pairs;components=parts
            buckets[k].update(str(zones[i]) for i,j in pairs-old)
            freq[k].update(int(i) for i in parts)
            w.writerow([f,k,len(pairs),len(parts),len(parts-components),len(components-parts),len(pairs-old),len(old-pairs)])

details={}
for k in levels(p):
    new=freq[k].keys()-freq[5].keys()
    details[k]=dict(added_by_zone=buckets[k],distinct=len(freq[k]),never_in_D=len(new),
                    max_frames_for_novel=max([freq[k][i] for i in new],default=0),
                    present_all_frames=sum(n==575 for n in freq[k].values()))
out.with_suffix('.json').write_text(json.dumps(details,indent=2)+'\n')
