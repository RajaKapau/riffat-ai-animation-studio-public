import bpy as b,numpy as np,sys,json
from pathlib import Path
w=Path(sys.argv[-2]);tag=sys.argv[-1];s=b.context.scene;arm=s.objects['Bentham_arm'];obj=s.objects['Bentham_mesh']
arm.animation_data.action=b.data.actions['D1 • '+tag]
assert not b.utils.blend_paths(absolute=True) or all(Path(p).exists() for p in b.utils.blend_paths(absolute=True) if p)
X=np.lib.format.open_memmap(w/(tag+'.npy'),mode='w+',dtype='f',shape=(575,len(obj.data.vertices),3))
poses=[];errors=[];cams=np.load(w/'fit.npz')['cam']
for i in range(575):
 s.frame_set(i+1);dg=b.context.evaluated_depsgraph_get();m=obj.evaluated_get(dg)
 x=np.empty(X.shape[1:],'f');m.data.vertices.foreach_get('co',x.ravel())
 M=np.asarray(m.matrix_world);X[i]=x@M[:3,:3].T+M[:3,3]
 c=s.camera.evaluated_get(dg);C=np.array(c.matrix_world)
 errors.append(abs(np.r_[C[:3,3],C[:3,:3].T.ravel(),c.data.lens/36,c.data.shift_x,c.data.shift_y]-cams[i]).max())
 poses.append([np.array(arm.matrix_world@arm.pose.bones[n].matrix) for n in ['頭','左目','右目','左腕','左ひじ','左手首','右腕','右ひじ','右手首','上半身3','下半身']])
 if i%100==0:print(tag,i,max(errors),flush=True)
X.flush();np.savez(w/(tag+'-native.npz'),pose=poses,errors=errors)
assert max(np.asarray(errors)[np.load(w/"fit.npz")["good"]])<1e-5 and np.isfinite(X).all()
