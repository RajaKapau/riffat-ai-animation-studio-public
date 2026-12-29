import bpy as b
from pathlib import Path
s=b.context.scene;o=s.objects['Kirana.Skin'];old=o.data
assert len(old.vertices)==3500 and len(old.polygons)==3000 and not old.shape_keys
verts=[];weights=[];remap={}
for start in range(0,3500,70):
 for ring in range(7):
  row=list(range(start+ring*10,start+ring*10+10))
  for ids in ([row] if ring in (0,6) else [[i] for i in row]):
   p=old.vertices[ids[0]].co.copy()
   w={}
   for i in ids:
    v=old.vertices[i]
    assert (p-v.co).length<1e-7
    remap[i]=len(verts)
    for g in v.groups:w[g.group]=w.get(g.group,0)+g.weight/len(ids)
   assert abs(sum(w.values())-1)<1e-6
   verts.append(p);weights.append(w)
faces=[list(dict.fromkeys(remap[i] for i in f.vertices)) for f in old.polygons]
mesh=b.data.meshes.new('Kirana.Poles06')
mesh.from_pydata(verts,[],faces)
for mat in old.materials:mesh.materials.append(mat)
for a,d in zip(old.polygons,mesh.polygons):
 d.use_smooth=a.use_smooth;d.material_index=a.material_index
assert not mesh.validate() and len(mesh.vertices)==2600
names=[g.name for g in o.vertex_groups]
o.data=mesh
for name in names:o.vertex_groups.new(name=name)
for i,w in enumerate(weights):
 for group,value in sorted(w.items(),key=lambda kv:-kv[1]):
  o.vertex_groups[group].add([i],value/sum(w.values()),'REPLACE')
mesh.update()
s.frame_set(1)
b.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'Kirana06.blend'),compress=True)
