import bpy as b,numpy as np
s=b.context.scene
obs=[o for o in s.objects if o.type=='MESH' and o.name!='Bentham_mesh']
k=s.objects['Bentham_mesh'].data.shape_keys.key_blocks
frames=[];morph=[]
for f in range(1,576):
 s.frame_set(f);g=b.context.evaluated_depsgraph_get()
 tv=[];v=[];idx=[]
 for i,o in enumerate(obs):
  ev=o.evaluated_get(g);me=ev.data
  tv.extend([[len(v)+j for j in p.vertices] for p in me.loop_triangles])
  idx.extend([i*2+p.material_index for p in me.loop_triangles])
  v.extend([ev.matrix_world@x.co for x in me.vertices])
 frames.append(v);morph.append([x.value for x in k])
np.savez('stage.npz',x=np.array(frames,'f'),idx=idx,tri=tv,morph=morph,names=[x.name for x in k])
