"""Original engineering-only waving robot and motion. No imported assets."""
import bpy
import json
from math import radians
from pathlib import Path

bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.frame_end = 12
s.render.fps = 24
bpy.ops.object.armature_add(enter_editmode=True)
rig = bpy.context.object
root = rig.data.edit_bones[0]
root.name = 'Body'
arm = rig.data.edit_bones.new('Wave')
arm.head, arm.tail, arm.parent = (.3,0,.85), (.9,0,.85), root
bpy.ops.object.mode_set(mode='OBJECT')
pose = rig.pose.bones['Wave']
pose.rotation_mode = 'XYZ'
for frame, angle in json.loads(Path('wave.json').read_text()):
    pose.rotation_euler.x = radians(angle)
    pose.keyframe_insert('rotation_euler', frame=frame)

for i, (pos, scale, color) in enumerate([
        ((0,0,.53),(.32,.21,.45),(.04,.5,.62)),
        ((0,0,1.28),(.42,.26,.26),(1,.5,.06)),
        ((-.16,-.27,1.32),(.05,.035,.07),(.01,.01,.02)),
        ((.16,-.27,1.32),(.05,.035,.07),(.01,.01,.02)),
        ((.65,0,.85),(.35,.09,.09),(.95,.22,.03))]):
    bpy.ops.mesh.primitive_cube_add(location=pos)
    obj = bpy.context.object
    obj.scale = scale
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    mat = bpy.data.materials.new('Paint')
    mat.diffuse_color = (*color,1)
    obj.data.materials.append(mat)
    group = obj.vertex_groups.new(name='Wave' if i == 4 else 'Body')
    group.add(list(range(8)), 1, 'REPLACE')
    obj.modifiers.new('Skin','ARMATURE').object = rig
bpy.ops.object.camera_add(location=(.25,-6,.8), rotation=(radians(90),0,0))
s.camera = bpy.context.object
s.camera.data.type = 'ORTHO'
s.camera.data.ortho_scale = 3.5
s.world = bpy.data.worlds.new('Sky')
s.world.color = (.4,.48,.6)
bpy.ops.object.light_add(type='AREA', location=(0,-3,4), rotation=(.7,0,0))
bpy.context.object.data.energy = 230


def save(name):
    bpy.ops.wm.save_as_mainfile(filepath=str(Path.cwd()/(name+'.blend')), copy=True)


save('good')
group.add([0], .25, 'REPLACE')
save('weights')
group.add([0], 1, 'REPLACE')
s.camera.location.x = 5
save('framing')
s.camera.location.x = .25
obj.modifiers.new('Sim','CLOTH')
save('physics')
obj.modifiers.remove(obj.modifiers[-1])
image = bpy.data.images.new('Missing', width=8, height=8)
image.source = 'FILE'
image.filepath = '//missing.png'
image.use_fake_user = True
save('external')
