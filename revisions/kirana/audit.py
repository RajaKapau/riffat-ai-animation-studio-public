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
tag='A' if Path(b.data.filepath).name=='Dance.blend' else 'B'
rows=[];points=[];angles=[]
multi=[v.index for v in o.data.vertices if len(v.groups)>1]
rest=np.array([v.co[:] for v in o.data.vertices])
def lengths(x):return np.linalg.norm(x[edges[:,0]]-x[edges[:,1]],axis=1)
for f in F:
 m,x=geom(f);m.calc_loop_triangles()
 assert x.shape==(3500,3) and np.isfinite(x).all()
 edges=np.array([e.vertices[:] for e in m.edges])
 tri=np.array([e.vertices[:] for e in m.loop_triangles])
 # Blender may retessellate quads; hash stable polygon connectivity separately.
 digest=hashlib.sha256(edges.tobytes()+np.array([p.vertices[:] for p in m.polygons]).tobytes()).hexdigest()
 a,d,h=x[tri].transpose(1,0,2)
 area=np.linalg.norm(np.cross(d-a,h-a),axis=1)/2
 L=lengths(rest);valid=L>1e-6;stretch=lengths(x)[valid]/L[valid]
 C=s.camera;cam=np.c_[x,np.ones(len(x))]@np.array(C.matrix_world.inverted()).T
 margin=.5-abs(cam[:,:2]).max(0)/C.data.ortho_scale*np.array([640/360,1])
 depth=-cam[:,2]
 assert depth.min()>C.data.clip_start and depth.max()<C.data.clip_end
 movement=float(np.linalg.norm(x-points[-1],axis=1).max()) if points else None
 points.append(x)
 angles.append([p.rotation_quaternion[:] for p in r.pose.bones])
 # Distance to assigned animated segment, compared with rest distance.
 def distance(v,start,end):
  t=end-start
  return np.linalg.norm(v-start-np.clip((v-start)@t/(t@t),0,1)[:,None]*t,axis=1)
 excess=[];skin=[]
 for pb in r.pose.bones:
  ids=groups==pb.name
  if not ids.any():continue
  u=distance(x[ids],np.array(r.matrix_world@pb.head),np.array(r.matrix_world@pb.tail))
  v=distance(rest[ids],np.array(pb.bone.head_local),np.array(pb.bone.tail_local))
  excess.extend((u-v).tolist())
  rigid=np.c_[rest[ids],np.ones(ids.sum())]@np.array(r.matrix_world@pb.matrix@pb.bone.matrix_local.inverted()).T
  skin.extend(np.linalg.norm(x[ids]-rigid[:,:3],axis=1))
 hits=None
 if f%5==1 or f==120:
  tree=BVHTree.FromPolygons(x.tolist(),tri.tolist(),all_triangles=True)
  hits=sum(i<j and tri[i,0]//70!=tri[j,0]//70 for i,j in tree.overlap(tree))
 rows.append(dict(frame=f,skinMax=max(skin),skin1mm=int(sum(np.array(skin)>.001)),hash=digest,marginX=margin[0],marginY=margin[1],minZ=x[:,2].min(),motion=movement,nearZero=int(sum(area<1e-10)),shortEdges=int(sum(~valid)),minRatio=stretch.min(),maxRatio=stretch.max(),stray30mm=sum(v>.03 for v in excess),excess=max(excess),overlap=hits,**{a:x[ix,2].min() for a,ix in feet.items()}))
P=np.stack(points)
if tag=='A':np.savez('base.npz',P=P,angles=angles)
base=np.load('base.npz');c=pairs(base['P']);native=pairs(P)
def unit(a):return a/np.linalg.norm(a,axis=2,keepdims=True)
report=dict(multi=len(multi),fixed=slide(P,c),native=slide(P,native),pairs=native,rows=rows,poseDeg=float(np.degrees(2*np.arccos(np.clip(abs((unit(np.array(angles))*unit(base['angles'])).sum(2)),0,1))).max()))
if multi:
 delta=(P-base['P'])-(P-base['P'])[:,[0]]
 report['relativeMm']=np.percentile(np.linalg.norm(delta[:,multi],axis=2)*1000,[50,95,100]).tolist()
Path(tag+'.json').write_text(json.dumps(report,allow_nan=False,default=lambda v:v.item()))
print(tag,{k:v for k,v in report.items() if k not in ('rows','pairs')})
for k in rows[0]:
 v=[a[k] for a in rows if a[k]!=None]
 print(k,min(v),max(v),len(set(v)))
