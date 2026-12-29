import bpy as b,numpy as np,json
from mathutils import Vector,Matrix
from mathutils.bvhtree import BVHTree
from pathlib import Path
D=Path.cwd()
s=b.context.scene
r=s.objects['T01.Kirana'];o=s.objects['Kirana.Skin'];root=s.objects['Contact']
F=range(1,121)
assert len(r.data.bones)==31 and s.frame_end==120 and s.render.fps==30
assert all(len(v.groups)==1 and v.groups[0].weight==1 for v in o.data.vertices)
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
P=np.stack([geom(f)[1] for f in F])
c=pairs(P)
assert len(c)==126
I=np.eye(120);A=np.diff(I,axis=0);H=np.diff(A,axis=0)
def solve(side):
 rows=[(t,P[t,i,:2]-P[t-1,i,:2]) for a,t,i in c if a in side]
 B=np.array([A[t-1] for t,v in rows])
 return np.linalg.solve(B.T@B+.009*I+.04*A.T@A+.08*H.T@H,-B.T@np.array([v for t,v in rows]))
X=solve('lr')
Y={a:solve(a)-X for a in feet}
# Correct the shared trajectory and bake a reach-limited residual per leg.
turns=[]
for t,f in enumerate(F):
 s.frame_set(f)
 root.location+=Vector((*X[t],-.0008))
 root.keyframe_insert('location',frame=f)
 for a in feet:
  u,l,w=[r.pose.bones[a+n] for n in ('femur','tibia','foot')]
  h,k,p=u.head.copy(),l.head.copy(),w.head.copy()
  d=Vector((*Y[a][t],0))
  L,M=(k-h).length,(p-k).length
  axis=(p-h).normalized()
  pole=(k-h)-axis*(k-h).dot(axis)
  if pole.length<1e-5:continue
  old=[v.rotation_quaternion.copy() for v in (u,l,w)]
  while d.length>1e-7:
   z=p+d-h;dist=z.length;z.normalize()
   if abs(L-M)<dist<L+M:
    j=(L*L-M*M+dist*dist)/(2*dist)
    knee=h+j*z+(pole-z*pole.dot(z)).normalized()*max(0,L*L-j*j)**.5
    R=[(k-h).rotation_difference(knee-h),(p-k).rotation_difference(p+d-knee)]
    if max(q.angle for q in R)<.065:break
   d*=.65
  else:continue
  targets=[q.to_matrix()@v.matrix.to_3x3() for q,v in zip(R,(u,l))]+[w.matrix.to_3x3().copy()]
  for v,T,q in zip((u,l,w),targets,old):
   local=v.bone.matrix_local.inverted()@v.parent.bone.matrix_local@v.parent.matrix.inverted()
   rot=(local.to_3x3()@T).to_quaternion();rot.make_compatible(q)
   turns.append(float(np.degrees(rot.rotation_difference(q).angle)))
   v.rotation_quaternion=rot;v.keyframe_insert('rotation_quaternion',frame=f)
   b.context.view_layer.update()
# Dual quaternion blending near both ends of each hinge.
o.modifiers['Skin'].use_deform_preserve_volume=True
for a in feet:
 for child,width in [('tibia',.135),('radius',.09)]:
  bone=r.data.bones[a+child]
  for n,m in [(bone.name,bone.parent.name),(bone.parent.name,bone.name)]:
   for i in np.where(groups==n)[0]:
    v=o.data.vertices[int(i)]
    x=min(1,(v.co-bone.head_local).length/width)
    weight=.25*(1-x*x*(3-2*x))
    if weight>.001:
     for name,val in [(n,1-weight),(m,weight)]:o.vertex_groups[name].add([int(i)],val,'REPLACE')
s.frame_set(1)
b.ops.wm.save_as_mainfile(filepath=str(D/'Kirana05.blend'),compress=True)
Q=np.stack([geom(f)[1] for f in F])
print('RESULT',slide(P,c),slide(Q,c),len(pairs(Q)),slide(Q,pairs(Q)),max(turns),Q[:,:,2].min(),np.linalg.norm(Q-P,axis=2).max())
