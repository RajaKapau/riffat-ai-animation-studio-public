from pathlib import Path
from mathutils import Quaternion
import bpy as b, json,numpy as np
s=b.context.scene
rig=s.objects['Riffat.Pixiv']
P=rig.pose.bones
data=json.load(open('simulation.json'))
prev={}
mat=[]
errors=[]
for f in range(1,121):
    s.frame_set(f)
    row=data[str(f)]
    for n,rot in row['rot'].items():
        p=P[n]
        q=Quaternion(rot)
        if n in prev:q.make_compatible(prev[n])
        prev[n]=q
        p.rotation_mode='QUATERNION'
        p.rotation_quaternion=q
        p.keyframe_insert('rotation_quaternion',frame=f)
    b.context.view_layer.update()
    mat.append([np.array(P[n].matrix) for n in prev])
    errors.append(max(np.linalg.norm(np.array(P[n].head)-v) for n,v in row['sim'].items()))
print('solver transfer max m',max(errors))
np.save('sequential.npy',mat)
s.frame_set(1)
b.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'Salsa-Hair.blend'),compress=True)
