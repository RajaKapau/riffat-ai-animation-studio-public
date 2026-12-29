import bpy as b,json
from pathlib import Path
D=Path(__file__).resolve().parent
cfg=json.loads((D/'config.json').read_text())
s=b.context.scene;r=s.objects[cfg['rig']];o=s.objects[cfg['mesh']]
assert [x for x in s.objects if x.type=='ARMATURE']==[r] and o.modifiers['Skin'].object==r
mapping=dict(hips='root',spine='lowerback',chest='thorax',neck='upperneck',head='head')
for side in ['left','right']:
 for part,name in zip(['UpperArm','LowerArm','Hand','UpperLeg','LowerLeg','Foot','Toes'],['humerus','radius','hand','femur','tibia','foot','toes']):
  mapping[side+part]=side[0]+name
ids={n:[v.index for v in o.data.vertices if v.groups[0].group==o.vertex_groups[n].index] for n in mapping.values()}
assert all(ids.values()) and s.frame_end==120 and s.render.fps==30
import numpy as np, math
from mathutils import Vector as V
def scan():
 P=[]
 for f in range(1,121):
  s.frame_set(f);e=o.evaluated_get(b.context.evaluated_depsgraph_get())
  P.append([tuple(e.matrix_world@v.co) for v in e.data.vertices])
 return np.array(P)
def contacts(P):
 d=[]
 for t in range(1,120):
  for side in 'lr':
   ix=ids[side+'foot']+ids[side+'toes'];i=ix[P[t,ix,2].argmin()]
   if P[t-1,i,2]<.012 and P[t,i,2]<.012:d.append((t,P[t,i,:2]-P[t-1,i,:2]))
 return d
P=scan();c=contacts(P);I=np.eye(120);A=np.diff(I,axis=0);B=np.array([A[t-1] for t,v in c])
X=np.linalg.solve(B.T@B+.014*I+.15*A.T@A+.4*np.diff(A,axis=0).T@np.diff(A,axis=0),-B.T@np.array([v for t,v in c]))
def add(kind,name,loc):
 data=getattr(b.data,kind).new(name) if kind else None
 obj=b.data.objects.new(name,data);s.collection.objects.link(obj);obj.location=loc;return obj
root=add(None,'Contact',(0,0,0));r.parent=o.parent=root
for f,(x,y) in enumerate(X,1):
 root.location=(x,y,0);root.keyframe_insert('location',frame=f)
Q=scan()
assert np.max(abs(Q-P-np.pad(X,((0,0),(0,1)))[:,None,:]))<1e-5
def stats(c):return np.percentile([1000*np.linalg.norm(v) for t,v in c],[50,95,100]).tolist()
print(stats(c),stats(contacts(Q)),Q.min((0,1)),Q.max((0,1)),abs(X).max())
for p in o.data.polygons:p.use_smooth=True
cam=add('cameras','Portrait',(0,-6,1.65));s.camera=cam;cam.data.type='ORTHO';cam.rotation_euler=(math.pi/2-.12,0,0)
def project(P):return np.stack([P[:,:,0],P[:,:,2]*math.cos(.12)+P[:,:,1]*math.sin(.12)],2)
U=project(Q);lo=U.min(1);hi=U.max(1)
cx=(lo[:,0]+hi[:,0])/2;cx=np.convolve(np.pad(cx,15,mode='edge'),np.hanning(31)/15,'valid')
cy=(lo[:,1].min()+hi[:,1].max())/2
scale=max((hi[:,1].max()-lo[:,1].min())/.82,abs(U[:,:,0]-cx[:,None]).max()*2*640/360/.86)
cam.data.ortho_scale=scale
for f,x in enumerate(cx,1):
 cam.location=(x,-6,(cy+6*math.sin(.12))/math.cos(.12));cam.keyframe_insert('location',frame=f)
print('scale',scale,'cx',cx.min(),cx.max())
s.world=b.data.worlds.new('Soft');s.world.color=(.68,.68,.76)
def mat(name,col):
 m=b.data.materials.new(name);m.diffuse_color=(*col,1);return m
def plane(name,loc,col,wall=False):
 b.ops.mesh.primitive_plane_add(size=100,location=loc);a=b.context.object;a.name=name;a.data.materials.append(mat(name,col))
 if wall:a.rotation_euler.x=math.pi/2
plane('Mint',(0,0,0),(.38,.79,.73));plane('Blush',(0,2,0),(1,.67,.72),True)
b.ops.mesh.primitive_cylinder_add(vertices=128,radius=.94,depth=.01,location=(cx.mean(),1.98,1.06),rotation=(math.pi/2,0,0));b.context.object.data.materials.append(mat('Cream',(1,.89,.76)))
b.ops.object.light_add(type='SUN',location=(-3,-4,6));a=b.context.object;a.rotation_euler=V((.45,.42,-1)).to_track_quat('-Z','Y').to_euler();a.data.energy=2;a.data.angle=.045
s.render.engine='CYCLES';s.cycles.device='CPU';s.cycles.samples=5;s.cycles.max_bounces=0;s.cycles.use_denoising=False
R=s.render;R.threads_mode='FIXED';R.threads=2;R.resolution_x=360;R.resolution_y=640;R.resolution_percentage=100;R.image_settings.file_format='PNG';R.filepath='//frames/';R.use_persistent_data=True
for m in list(o.data.materials)+[b.data.materials[n] for n in ("Blush","Mint","Cream")]:
 col=tuple(m.diffuse_color);m.use_nodes=True;n=m.node_tree.nodes;l=m.node_tree.links.new;d=n.new("ShaderNodeBsdfDiffuse");d.inputs[0].default_value=col;e=n.new("ShaderNodeEmission");e.inputs[0].default_value=col;e.inputs[1].default_value=.53;mix=n.new("ShaderNodeAddShader");l(d.outputs[0],mix.inputs[0]);l(e.outputs[0],mix.inputs[1]);l(mix.outputs[0],n.get("Material Output").inputs[0])
 m.cycles.emission_sampling="NONE"
s.world.color=(0,0,0);s.cycles.samples=6
s.view_settings.view_transform='Standard'
s.frame_set(1);b.ops.file.pack_all();b.ops.wm.save_as_mainfile(filepath=str(D/'Dance.blend'))
(D/'contact.json').write_text(json.dumps(dict(before_mm=stats(c),after_mm=stats(contacts(Q)),pairs=len(c),xy_m=X.tolist()),indent=2))
