import bpy as b, json, math, re
from pathlib import Path
from mathutils import Vector as V, Euler, Matrix
D=Path(__file__).resolve().parent
cfg=json.loads((D/'config.json').read_text())
def rot(a): return Euler(tuple(map(math.radians,a)),'XYZ').to_matrix()
B=rot([90,0,0])
scale=.0254/.45
asf=(D/'61.asf').read_text()
assert ':version 1.10' in asf and 'order TX TY TZ RX RY RZ' in asf
bones={}
for chunk in asf.split(':bonedata')[1].split(':hierarchy')[0].split('begin')[1:]:
 d={w[0]:w[1:] for l in chunk.splitlines() if (w:=l.split())}
 assert d['axis'][3]=='XYZ'
 bones[d['name'][0]]=(B@V(list(map(float,d['direction'])))*float(d['length'][0])*scale,rot(map(float,d['axis'][:3])),d.get('dof',[]))
parent={}
for line in asf.split(':hierarchy')[1].splitlines():
 w=line.split()
 for n in w[1:]: parent[n]=w[0]
frames={}
for l in (D/'61_01.amc').read_text().splitlines():
 if l.isdigit(): f=int(l);frames[f]={}
 elif l and l[0].isalpha():
  w=l.split();frames[f][w[0]]=list(map(float,w[1:]))
assert ':FULLY-SPECIFIED\n:DEGREES' in (D/'61_01.amc').read_text()
b.ops.wm.read_factory_settings(use_empty=True)
s=b.context.scene;s.render.fps=cfg['fps'];s.frame_end=cfg['frames']
a=b.data.armatures.new('ASF61');r=b.data.objects.new(cfg['rig'],a)
s.collection.objects.link(r);b.context.view_layer.objects.active=r
b.ops.object.mode_set(mode='EDIT')
E=a.edit_bones
e=E.new('root');e.tail=(0,0,.09)
for n,p in parent.items():
 e=E.new(n);e.parent=E[p];e.head=E[p].tail if p!='root' else V();e.tail=e.head+bones[n][0]
b.ops.object.mode_set(mode='OBJECT')
verts=[];faces=[];colors=[];groups={}
palette={'peach':'ffc198','ink':'14122b','mint':'19cac1','rose':'ff3862','snow':'ffffff','blue':'4136a7'}
def shape(n,center,size,c,axis=Matrix.Identity(3)):
 start=len(verts)
 for j in range(7):
  t=(j-3)*math.pi/6
  for i in range(10):
   u=i*math.pi/5
   x,y,z=size
   verts.append(center+axis@V((x*math.cos(u)*math.cos(t),y*math.sin(u)*math.cos(t),z*math.sin(t))))
   if j:
    k=start+j*10+i;h=start+j*10+(i+1)%10
    faces.append((k-10,h-10,h,k));colors.append(list(palette).index(c))
 groups.setdefault(n,[]).extend(range(start,len(verts)))
for bone in a.bones:
 n=bone.name
 if n=='head':continue
 width,col=.035,'peach'
 for key,w,c in [('root',.135,'blue'),('hipjoint',.083,'blue'),('femur',.068,'ink'),('tibia',.053,'ink'),('foot',.057,'mint'),('toes',.048,'snow'),('back',.129,'blue'),('thorax',.146,'mint'),('clavicle',.068,'mint'),('humerus',.052,'mint'),('radius',.04,'peach'),('thumb',.012,'peach'),('fingers',.023,'peach')]:
  if key in n:width,col=w,c
 shape(n,(bone.head_local+bone.tail_local)/2,(width,bone.length/2+width*.63,width*.85),col,bone.matrix_local.to_3x3())
H=a.bones['head'].head_local+V((0,0,.093))
def face(x,y,z,w,d,h,c):shape('head',H+V((x,y,z)),(w,d,h),c)
face(0,0,0,.149,.135,.161,'peach')
face(0,.036,.044,.167,.152,.167,'ink')
face(0,-.128,-.064,.024,.008,.007,'rose')
for i in [-1,1]:
 face(i*.056,-.124,0,.032,.017,.046,'ink')
 face(i*.056,-.136,-.009,.022,.01,.029,'mint')
 face(i*.056-.007,-.145,.012,.009,.005,.012,'snow')
 face(i*.14,-.047,.006,.039,.063,.155,'ink')
 face(i*.158,.048,.146,.063,.065,.066,'rose')
 face(i*.179,.079,.062,.061,.061,.136,'blue')
for i in range(-2,3):face(i*.049,-.103,.11+.013*(i%2),.045,.045,.085,'ink')
m=b.data.meshes.new('Skin');m.from_pydata(verts,[],faces);m.update()
o=b.data.objects.new(cfg['mesh'],m);s.collection.objects.link(o)
for c,h in palette.items():
 mat=b.data.materials.new(c);mat.diffuse_color=tuple((v/255)**2.2 for v in bytes.fromhex(h))+(1,);m.materials.append(mat)
for poly,c in zip(m.polygons,colors):poly.material_index=c
for n,ids in groups.items():o.vertex_groups.new(name=n).add(ids,1,'REPLACE')
o.modifiers.new('Skin','ARMATURE').object=r
def points():
 ev=o.evaluated_get(b.context.evaluated_depsgraph_get())
 return [ev.matrix_world@v.co for v in ev.data.vertices]
prev={};offsets=[]
for j in range(s.frame_end):
 f=cfg['start']+j*cfg['source_hz']//cfg['fps'];data=frames[f]
 s.frame_set(j+1)
 for pb in r.pose.bones:
  n=pb.name;L=pb.bone.matrix_local.to_3x3()
  if n=='root':
   P=B@V(data[n][:3])*scale
   if not j:origin=V((P.x,P.y,0))
   pb.location=L.transposed()@(P-origin);R=rot(data[n][3:])
  else:
   _,C,dof=bones[n];angles=[0.,0.,0.]
   assert len(dof)==len(data.get(n,[]))
   for ch,value in zip(dof,data.get(n,[])): angles['xyz'.index(ch[1])]=value
   R=C@rot(angles)@C.transposed()
  q=(L.transposed()@B@R@B.transposed()@L).to_quaternion()
  if n in prev:q.make_compatible(prev[n])
  prev[n]=q;pb.rotation_quaternion=q;pb.keyframe_insert('rotation_quaternion',frame=j+1)
 b.context.view_layer.update()
 dz=.001-min(v.z for v in points());offsets.append(dz)
 pb=r.pose.bones['root'];pb.location+=pb.bone.matrix_local.to_3x3().transposed()@V((0,0,dz));pb.keyframe_insert('location',frame=j+1)
s.frame_set(1)
b.ops.wm.save_as_mainfile(filepath=str(D/'Kirana.blend'))
(D/'offsets.json').write_text(json.dumps(offsets))
