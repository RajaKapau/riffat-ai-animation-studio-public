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
# Sample the midpoint of each new intersection segment. Check line of sight
# against character triangles only, treating all materials as opaque.
from mathutils.geometry import intersect_ray_tri
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
from itertools import combinations

def midpoint(a,c):
    hits=[]
    for src,dst in ((a,c),(c,a)):
        for start,end in combinations(src,2):
            segment=end-start
            if segment.length<1e-8:continue
            hit=intersect_ray_tri(*dst,segment.normalized(),start,True)
            if hit is not None and (hit-start).length<=segment.length+1e-7:
                hits.append(hit)
    if len(hits)<2:return None
    a,c=max(combinations(hits,2),key=lambda h:(h[0]-h[1]).length)
    return (a+c)*.5

report={}
front=t[panel]
trim=t[others]
for f in [1,15,58,61,67,69,72,95,210,325,351,453,575]:
    s.frame_set(f)
    camera=s.camera
    report[f]={}
    assert camera.data.type=='PERSP'
    for k in levels(p):
        set_controls(s,p,bust_size=k)
        b.context.view_layer.update()
        obj=o.evaluated_get(b.context.evaluated_depsgraph_get())
        co=array(obj.data.vertices,'co',3).reshape(-1,3)
        pairs=set(first(co).overlap(second(co)))
        if k==p['size']['baseline']:
            base=pairs
            continue
        start=obj.matrix_world.inverted()@camera.matrix_world.translation
        tree_all=BVHTree.FromPolygons(co.tolist(),t.tolist(),all_triangles=True)
        counts=Counter()
        points=[]
        for i,j in sorted(pairs-base):
            center=midpoint(*[[Vector(co[l]) for l in face] for face in (front[i],trim[j])])
            if center is None:
                counts['unknown']+=1
                continue
            screen=world_to_camera_view(s,camera,obj.matrix_world@center)
            if not (0<=screen.x<=1 and 0<=screen.y<=1 and screen.z>0):
                counts['outside']+=1
                continue
            direction=center-start
            hit=tree_all.ray_cast(start,direction.normalized())[-1]
            if hit is None:counts['unknown']+=1
            elif hit<direction.length-2e-5:counts['covered']+=1
            else:
                counts['exposed']+=1
                points.append([round(screen.x,5),round(1-screen.y,5)])
        report[f][k]=dict(added=len(pairs-base),counts=dict(counts),screen_uv=points)
out.write_text(json.dumps(report,indent=2)+'\n')
