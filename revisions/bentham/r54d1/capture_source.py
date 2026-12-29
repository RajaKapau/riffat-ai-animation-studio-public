import bpy as b,sys,numpy as np
from pathlib import Path
w=Path(sys.argv[-1]);s=b.context.scene;o=b.data.objects['Bentham_arm']
assert o.animation_data.action.name=='R5.4B.2 • D'
bones=[o.pose.bones[n] for n in ['頭','左目','右目','左腕','左ひじ','左手首','右腕','右ひじ','右手首','上半身3','下半身']]
for p in bones:print(p.name,p.parent.name,p.rotation_mode,[c.type for c in p.constraints],flush=True)
print(o.matrix_world,s.camera,s.render.film_transparent,[x.name for x in s.objects if x.type=='MESH' and not x.hide_render][:10],flush=True)
rows=[]
for f in range(1,576):
 s.frame_set(f)
 rows.append([[np.array(o.matrix_world@p.matrix),np.array(p.matrix_basis)] for p in bones])
np.savez(w/'source.npz',world=np.array(rows)[:,:,0],basis=np.array(rows)[:,:,1],rest=np.array([p.bone.matrix_local for p in bones]))
