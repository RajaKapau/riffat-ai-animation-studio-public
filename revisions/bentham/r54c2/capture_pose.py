"""Record the actual camera, rig and post-modifier surfaces in Blender, with no scripts at playback."""
import sys,json,hashlib
from pathlib import Path
import bpy as b,numpy as np
w=Path(sys.argv[-2]);tag=sys.argv[-1]
s=b.context.scene;obj=s.objects['Bentham_mesh'];arm=s.objects['Bentham_arm']
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r54c1'))
import build
if tag=='before':
    build.direct(w,'BC',True)
    s['Camera convention']='Owner -30, opposite C.1, CU-B unchanged'
cam=s.camera
print('ACTIVE',cam.name,cam.parent,len(cam.constraints),arm.parent,obj.parent,arm.matrix_world,flush=True)
q=build.load(w,'BC')
X=np.lib.format.open_memmap(w/(tag+'.npy'),mode='w+',dtype='f',shape=(575,len(obj.data.vertices),3))
cameras=[];poses=[];err=[]
for i in range(575):
    s.frame_set(i+1)
    dg=b.context.evaluated_depsgraph_get()
    mesh=obj.evaluated_get(dg)
    x=np.empty(X.shape[1:],'f');mesh.data.vertices.foreach_get('co',x.ravel())
    m=np.array(mesh.matrix_world,dtype='f');X[i]=x@m[:3,:3].T+m[:3,3]
    c=cam.evaluated_get(dg);C=np.array(c.matrix_world)
    a=np.r_[C[:3,3],C[:3,:3].T.ravel(),c.data.lens/36,c.data.shift_x,c.data.shift_y]
    cameras.append(a)
    assert np.max(abs(a-q['camera'][i]))<.00001
    poses.append(np.array(arm.matrix_world)@np.stack([np.array(arm.pose.bones[int(k)].matrix)for k in q['joints']]))
    err.append(max(np.max(abs(np.array(arm.pose.bones[int(k)].rotation_quaternion.to_matrix())-mat))for k,mat in zip(q['joints'],q['local'][i])))
    if i%80==0:print(i,'native',max(err),flush=True)
assert max(err)<1e-5
X.flush()
np.savez(w/(tag+'-pose.npz'),cams=cameras,pose=poses,error=err)
print('DONE',tag,flush=True)
