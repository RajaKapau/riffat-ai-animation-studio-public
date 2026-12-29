import bpy as b,json
from pathlib import Path
D=Path(__file__).resolve().parent
cfg=json.loads((D/'config.json').read_text())
s=b.context.scene;r=s.objects[cfg['rig']];o=s.objects[cfg['mesh']]
assert [x for x in s.objects if x.type=='ARMATURE']==[r] and o.modifiers['Skin'].object==r
mapping=dict(hips='root',spine='lowerback',chest='thorax',neck='upperneck',head='head')
for side in ['left','right']:
 for part,name in zip(['UpperArm','LowerArm','Hand','UpperLeg','LowerLeg','Foot','Toes'],['humerus','radius','hand','femur','tibia','foot','toes']):
  mapping[side+part]=side[0]+name
ids={n:[v.index for v in o.data.vertices if v.groups[0].group==o.vertex_groups[n].index] for n in mapping.values()}
assert all(ids.values()) and s.frame_end==120 and s.render.fps==30
from bpy_extras.object_utils import world_to_camera_view
assert not b.data.libraries and not b.utils.blend_paths() and len(r.data.bones)==31
rows=[];last=None
for f in range(1,121):
 s.frame_set(f);e=o.evaluated_get(b.context.evaluated_depsgraph_get())
 v=[e.matrix_world@a.co for a in e.data.vertices];assert len(v)==3500
 C=s.camera;M=C.matrix_world.inverted();q=[M@a for a in v]
 w=C.data.ortho_scale
 x=min(.5-abs(a.x)/w*640/360 for a in q);y=min(.5-abs(a.y)/w for a in q)
 z=min(a.z for a in v);d=max((a-h).length for a,h in zip(v,last)) if last else None
 assert min(x,y)>.04 and z>=0 and (d==None or d>1e-5)
 rows.append([f,x,y,z,d]);last=v
print([min(a) for a in list(zip(*rows[1:]))])
(D/'bounds.json').write_text(json.dumps(rows))
