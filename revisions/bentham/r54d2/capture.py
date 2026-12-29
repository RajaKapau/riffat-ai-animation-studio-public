import bpy as b,numpy as np,sys,json
from pathlib import Path
w=Path(sys.argv[-2]);tag=sys.argv[-1];s=b.context.scene;arm=s.objects['Bentham_arm'];obj=s.objects['Bentham_mesh']
assert arm.animation_data.action.name==('D1 • H1' if tag=='A' else 'D2 • H1 Clearance')
paths=b.utils.blend_paths(absolute=True)
assert all(Path(p).exists() for p in paths if p)
if tag=='A':
 data=dict(mods=[(m.name,m.type,m.show_render) for m in obj.modifiers],normals=obj.data.has_custom_normals,rigid=sum(bool(o.rigid_body) for o in s.objects),keys=[k.name for k in obj.data.shape_keys.key_blocks],materials=[(m.name,[(node.type,[(i.name,float(i.default_value),i.is_linked) for i in node.inputs if i.name in ('Roughness','Specular IOR Level')]) for node in m.node_tree.nodes if node.type in ('BSDF_PRINCIPLED','BSDF_ANISOTROPIC')]) for m in obj.data.materials],bones={p.name:[p.parent.name if p.parent else '',[c.type for c in p.constraints]] for p in arm.pose.bones},dependencies=len(paths))
 (w/'audit.json').write_text(json.dumps(data,ensure_ascii=False))
X=np.lib.format.open_memmap(w/(tag+'.npy'),mode='w+',dtype='f',shape=(575,len(obj.data.vertices),3))
poses=[];cams=[]
for i in range(575):
 s.frame_set(i+1);dg=b.context.evaluated_depsgraph_get();m=obj.evaluated_get(dg)
 x=np.empty(X.shape[1:],'f');m.data.vertices.foreach_get('co',x.ravel())
 M=np.asarray(m.matrix_world);X[i]=x@M[:3,:3].T+M[:3,3]
 c=s.camera.evaluated_get(dg);C=np.array(c.matrix_world)
 cams.append(np.r_[C[:3,3],C[:3,:3].T.ravel(),c.data.lens/36,c.data.shift_x,c.data.shift_y])
 if tag=='A':poses.append(np.asarray(arm.matrix_world)@np.array([p.matrix for p in arm.pose.bones]))
 if i%100==0:print(tag,i,flush=True)
X.flush();np.savez(w/(tag+'-native.npz'),pose=np.asarray(poses,'f'),cams=cams)
print('DONE',flush=True)
