"""Validate native baked curves and the source rig without time resampling."""
from pathlib import Path
import numpy as np,bpy as b,sys,json
from mathutils import Quaternion
w=Path(sys.argv[-1]);s=b.context.scene;cam=s.camera
assert not cam.parent and not cam.constraints and not cam.animation_data.drivers
def vec(o,key,f,n):
    return np.array([o.animation_data.action.fcurves.find(key,index=j).evaluate(f) for j in range(n)])
err=[]
for i,target in enumerate(np.load(w/'fit.npz')['cam']):
 f=i+1;q=Quaternion(vec(cam,'rotation_quaternion',f,4))
 pred=np.r_[vec(cam,'location',f,3),np.array(q.to_matrix()).T.ravel(),vec(cam.data,'lens',f,1)/36,vec(cam.data,'shift_x',f,1),vec(cam.data,'shift_y',f,1)]
 err.append(float(abs(pred-target).max()))
assert max(err)<1e-5
def curves(a):
 return {(f.data_path,f.array_index):[tuple(k.co) for k in f.keyframe_points] for f in a.fcurves}
base=curves(b.data.actions['R5.4B.2 • D']);result=dict(camera_keys=len(err),max_error=max(err))
for t in ['H1','H2']:
 d=curves(b.data.actions['D1 • '+t])
 changed=sorted(set(path for path,j in set(d)|set(base) if d.get((path,j))!=base.get((path,j))))
 assert len(changed)<=7
 result[t]=changed
print(result)
(w/'qc/curves.json').write_text(json.dumps(result,ensure_ascii=False,indent=2))
