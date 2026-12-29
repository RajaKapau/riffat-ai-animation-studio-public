"""Read transforms and expression drivers from the active edit, without saving."""
import bpy as b,numpy as np,json,sys,hashlib
from pathlib import Path
w=Path(sys.argv[-1]);s=b.context.scene;arm=b.data.objects['Bentham_arm'];mesh=b.data.objects['Bentham_mesh']
ks=mesh.data.shape_keys.key_blocks
assert hashlib.sha256(Path(b.data.filepath).read_bytes()).hexdigest()=='18c4fd2f56a2f0db3a88e2993e00cf1e9302c3c997d7aea76db957ba9b411142'
rig=arm.pose.bones
names=list(rig.keys())
print('key names',list(ks.keys())[:75],flush=True)
for i in [7,8,9,10,12,15,162,164,166,225,227,229]:
 p=rig[i];print(i,p.name,p.rotation_mode,tuple(p.lock_rotation),[(c.type,c.influence)for c in p.constraints],flush=True)
print('cam',s.camera.name,s.render.use_motion_blur,flush=True)
groups=[k for k in ks if any(x in k.name.lower() for x in ('blink','まばたき','ウィンク','笑い','瞳','eye','じと','なごみ'))]
P=[];M=[];Root=[];expr=[];lens=[]
for i in range(1,576):
 s.frame_set(i)
 def read(name):
    a=np.empty(len(rig)*16,'f');rig.foreach_get(name,a);return a.reshape(-1,4,4).transpose(0,2,1)
 P.append(read('matrix'));M.append(read('matrix_basis'))
 Root.append(np.array(arm.matrix_world));expr.append([k.value for k in groups])
 lens.append([s.camera.data.lens,s.camera.data.shift_x,s.camera.data.shift_y])
 if i in [1,55,100,209,500]:print(i,np.round(P[-1][8,:3,:3],3),np.round(M[-1][10,:3,:3],3),flush=True)
 if i in (1,60,575):
    np.savez(w/('pose.npz' if i==575 else 'early.npz'),names=names,pose=P,basis=M,root=Root,expr=expr,morphs=[k.name for k in groups],lens=lens)
 if i%100==0:print(i,flush=True)
