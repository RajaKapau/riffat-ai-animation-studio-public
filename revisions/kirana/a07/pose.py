import bpy as b,math
from mathutils import Quaternion
from pathlib import Path
s=b.context.scene;r=s.objects['T01.Kirana'];p=r.pose.bones['rfemur']
for f,w in enumerate([.25,.75,1,.75,.25],14):
 s.frame_set(f)
 rest=p.parent.matrix@p.parent.bone.matrix_local.inverted()@p.bone.matrix_local
 q=rest.to_quaternion()
 p.rotation_quaternion=q.inverted()@Quaternion((1,0,0),math.radians(1.8*w))@q@p.rotation_quaternion
 p.keyframe_insert('rotation_quaternion',frame=f)
s.frame_set(1)
b.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/'Kirana07.blend'),compress=True)
