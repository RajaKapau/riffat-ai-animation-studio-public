import bpy as b,numpy as np,sys,hashlib,json
from pathlib import Path
w=Path(sys.argv[-1])
s=b.context.scene
arm=s.objects['Bentham_arm']
assert arm.animation_data.action.name=='R5.4B.2 • D'
mats=[];root=[]
for i in range(575):
 s.frame_set(i+1)
 bones=arm.pose.bones
 data=np.empty(len(bones)*16,'f');bones.foreach_get('matrix',data)
 mats.append(data.reshape(-1,4,4).transpose(0,2,1))
 root.append(np.array(arm.matrix_world))
assert np.isfinite(mats).all()
np.savez(w/'mat.npz',mats=mats,root=root)
