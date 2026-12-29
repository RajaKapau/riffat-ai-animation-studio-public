"""Capture evaluated Blender samples. Temporary arrays are private and must stay outside Git."""
from pathlib import Path
import bpy as b, numpy as np,sys,hashlib,json
src=Path(__file__).resolve().parent
folder,tag,*arg=sys.argv[sys.argv.index('--')+1:]
cfg=json.loads((Path(arg[0]) if arg else src/'profiles/bentham.json').read_text())
out=Path(folder)/tag
out.mkdir(parents=True,exist_ok=True)
s=b.context.scene
o=s.objects[cfg['mesh']]
arm=s.objects[cfg['rig']]
assert all(s[k]==v for k,v in cfg['baseline'].items())
roles=cfg['roles']
bones=[arm.pose.bones[k] for k in roles.values()]
def arr(xs,k,w,dtype='f'):
 a=np.empty((len(xs),w),dtype)
 xs.foreach_get(k,a.ravel())
 return a
def digest(*items):
 h=hashlib.sha256()
 for row in items:h.update(np.asarray(row).tobytes())
 return h.hexdigest()
frames=range(s.frame_start,s.frame_end+1)
n=len(frames)
geo=o.data
base=arr(geo.vertices,'co',3)
tri=arr(geo.polygons,'vertices',3,'i')
uv=arr(geo.uv_layers.active.data,'uv',2)
slots=arr(geo.polygons,'material_index',1,'i')[:,0]
assert len(uv)==tri.size
maps=[]
for material in geo.materials:
 maps.append(next((node.image.filepath for node in material.node_tree.nodes if node.type=='TEX_IMAGE' and node.label=='base'),''))
np.savez(out/'geometry.npz',base=base,tri=tri,uv=uv,slots=slots,maps=maps)
P=np.lib.format.open_memmap(out/'mesh.npy',mode='w+',dtype='f',shape=(n,len(base),3))
world=[];local=[];cam=[];hashes=[];mesh=[];basis=[]
face=np.unique(tri[slots==cfg['face_slot']])
bg=[x for x in s.objects if x.type in ('MESH','ARMATURE') and x not in (arm,o)]
others=[p for p in arm.pose.bones if p not in bones]
def measure(f):
 s.frame_set(f)
 g=b.context.evaluated_depsgraph_get()
 ev=o.evaluated_get(g)
 V=arr(ev.data.vertices,'co',3)
 M=np.array(ev.matrix_world,dtype='f')
 cam=s.camera
 assert np.all(np.isfinite(V))
 projection=np.asarray(cam.calc_matrix_camera(g,x=s.render.resolution_x,y=s.render.resolution_y)@cam.matrix_world.inverted(),dtype='f')
 X=V@M[:3,:3].T+M[:3,3]
 pose=np.array([arm.matrix_world@p.matrix for p in bones])
 props=np.array([ob.matrix_world for ob in bg],dtype='f')
 parts=[arr(ob.pose.bones,'matrix',16) for ob in bg if ob.type=='ARMATURE']
 facekeys=arr(geo.shape_keys.key_blocks,'value',1)
 rest=arr(arm.pose.bones,'matrix_basis',16)
 return (X,pose,projection,digest(V,M),[digest(cam.matrix_world,cam.data.lens,projection),digest(facekeys),digest(props,*parts),digest(rest[static]),digest(arm.matrix_world),digest(arr(arm.pose.bones,'matrix',16))])
static=[i for i,p in enumerate(arm.pose.bones) if p not in bones]
for i,f in enumerate(frames):
 X,pose,projection,mh,h=measure(f)
 P[i]=X;world.append(pose);cam.append(projection);hashes.append(h);mesh.append(mh)
 local.append([p.rotation_quaternion[:] for p in bones])
 basis.append([p.location[:] for p in bones])
 if i%100==0:print(tag,f,flush=True)
for i in (0,n//2,n-1,0):
 X,pose,projection,mh,h=measure(frames[i])
 assert mesh[i]==mh and hashes[i]==h,i
P.flush()
np.savez(out/'rig.npz',names=list(roles),world=world,local=local,locations=basis,cam=cam,hashes=hashes,mesh=mesh,
         rest=[p.bone.matrix_local[:] for p in bones],fps=s.render.fps/s.render.fps_base)
print(tag,'saved',n,len(base),len(tri),maps,flush=True)
