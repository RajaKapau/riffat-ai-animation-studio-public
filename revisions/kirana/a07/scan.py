import bpy as b,numpy as np,json
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path
D=Path.cwd()
s=b.context.scene
r=s.objects['T01.Kirana'];o=s.objects['Kirana.Skin'];root=s.objects['Contact']
F=range(1,121)
assert len(r.data.bones)==31 and s.frame_end==120 and s.render.fps==30
assert all(abs(sum(g.weight for g in v.groups)-1)<1e-6 for v in o.data.vertices)
groups=np.array([o.vertex_groups[v.groups[0].group].name for v in o.data.vertices])
feet={a:np.where(np.isin(groups,[a+'foot',a+'toes']))[0] for a in 'lr'}
def geom(f):
 s.frame_set(f)
 e=o.evaluated_get(b.context.evaluated_depsgraph_get())
 m=e.data
 x=np.empty(len(m.vertices)*3,np.float32)
 m.vertices.foreach_get('co',x)
 return m,(np.c_[x.reshape(-1,3),np.ones(len(x)//3)]@np.array(e.matrix_world).T)[:,:3]
def pairs(P):
 out=[]
 for a,ix in feet.items():
  for t in range(1,120):
   i=int(ix[P[t,ix,2].argmin()])
   if max(P[t-1:t+1,i,2])<.012:out.append((a,t,i))
 return out
def slide(P,c):
 return np.percentile([1000*np.linalg.norm(P[t,i,:2]-P[t-1,i,:2]) for a,t,i in c],[50,95,100]).tolist()
import hashlib
assert not b.data.libraries and not b.utils.blend_paths()
import bmesh
tag={'Dance':'04','Kirana05':'05','Kirana06':'06','Kirana07':'07'}[Path(b.data.filepath).stem]
n=52 if tag in ('06','07') else 70
assert len(groups)==50*n
index=np.array([i//70*52+min(51,max(0,i%70-9)) for i in range(3500)]) if n==52 else np.arange(3500)
assert all(len(set(groups[i:i+n]))==1 for i in range(0,len(groups),n))
names=groups[::n]
def adjacent(i,j):
 a,d=[r.data.bones[names[k]] for k in (i,j)]
 return int(a==d or a.parent==d or d.parent==a)
adj=np.array([[adjacent(i,j) for j in range(50)] for i in range(50)])
from collections import Counter
from itertools import combinations
rows=[];frames=[]
for f in F:
 m,x=geom(f);m.calc_loop_triangles()
 T=np.array([t.vertices[:] for t in m.loop_triangles])
 tree=BVHTree.FromPolygons(x.tolist(),T.tolist(),all_triangles=True)
 hits=Counter(tuple(sorted((int(T[i,0]//52),int(T[j,0]//52)))) for i,j in tree.overlap(tree) if i<j and T[i,0]//52!=T[j,0]//52)
 if tag=='06':assert sum(hits.values())==json.load(open('base/06.json'))['rows'][f-1]['raw'][0]
 for (i,j),cnt in hits.items():rows.append([f,i,j,names[i],names[j],int(adj[i,j]),cnt])
 C=s.camera;cam=np.c_[x,np.ones(len(x))]@np.array(C.matrix_world.inverted()).T
 margin=.5-abs(cam[:,:2]).max(0)/C.data.ortho_scale*np.array([640/360,1])
 frames.append([f,*margin,x[:,2].min()])
 if f==1:print(list(enumerate(names)))
 np.savez('tmp/%d.npz'%f,x=x,T=T)
Path('hits.json').write_text(json.dumps(rows))
Path('bounds.json').write_text(json.dumps(frames))
print(sorted(set(tuple(sorted(a[3:5])) for a in rows if not a[5])))
