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
tag={'Dance':'04','Kirana05':'05','Kirana06':'06'}[Path(b.data.filepath).stem]
n=52 if tag=='06' else 70
assert len(groups)==50*n
index=np.array([i//70*52+min(51,max(0,i%70-9)) for i in range(3500)]) if n==52 else np.arange(3500)
assert all(len(set(groups[i:i+n]))==1 for i in range(0,len(groups),n))
names=groups[::n]
def adjacent(i,j):
 a,d=[r.data.bones[names[k]] for k in (i,j)]
 return int(a==d or a.parent==d or d.parent==a)
adj=np.array([[adjacent(i,j) for j in range(50)] for i in range(50)])
def overlaps(x,T):
 tree=BVHTree.FromPolygons(x.tolist(),T.tolist(),all_triangles=True)
 pairs=np.array(tree.overlap(tree));u,v=pairs[pairs[:,0]<pairs[:,1]].T
 a,d=T[u,0]//n,T[v,0]//n
 valid=a!=d
 far=valid & (adj[a,d]==0)
 return [int(valid.sum()),int(far.sum()),len(set(zip(np.minimum(a,d)[far],np.maximum(a,d)[far])))]
rows=[];points=[]
bm=bmesh.new();bm.from_mesh(o.data)
bad=sum(not e.is_manifold for e in bm.edges);bm.free()
for f in F:
 m,x=geom(f);m.calc_loop_triangles()
 assert np.isfinite(x).all()
 tri=np.array([t.vertices[:] for t in m.loop_triangles])
 a,d,h=x[tri].transpose(1,0,2)
 area=np.linalg.norm(np.cross(d-a,h-a),axis=1)/2
 keep=area>=1e-10
 raw=overlaps(x,tri)
 clean=overlaps(x,tri[keep]) if not keep.all() else raw
 points.append(x[index])
 rows.append(dict(frame=f,zero=int(sum(area==0)),near=int(sum(~keep)),minimum=float(area.min()),ground=float(x[:,2].min()),raw=raw,filtered=clean))
P=np.stack(points)
if tag=='04':Path('fixed.json').write_text(json.dumps(pairs(P)))
if tag=='05':np.save('reference.npy',P)
fixed=json.loads(Path('fixed.json').read_text())
native=pairs(P[:,np.unique(index,return_index=True)[1]])
out=dict(vertices=len(m.vertices),triangles=len(tri),nonmanifoldEdges=bad,unique=len({q.tobytes() for q in P}),rows=rows,fixed=slide(P,fixed),native=slide(P[:,np.unique(index,return_index=True)[1]],native),contacts=len(native))
if tag=='06':
 delta=np.linalg.norm(P-np.load('reference.npy'),axis=2)
 out['deltaMax']=float(delta.max())
 out['deltaPerFrame']=delta.max(1).tolist()
Path(tag+'.json').write_text(json.dumps(out,allow_nan=False))
print(tag,{k:v for k,v in out.items() if k not in ('rows','deltaPerFrame')})
