"""Offline import of one pinned asset. Run via fox_test.py."""
import hashlib
from pathlib import Path
import bpy
from mathutils import Vector

base = Path.cwd()
glb = base/'Fox.glb'
if hashlib.sha256(glb.read_bytes()).hexdigest() != 'd97044e701822bac5a62696459b27d7b375aada5de8574ed4362edbba94771f7':
    raise ValueError('Fox GLB')
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.render.fps = 24
bpy.ops.import_scene.gltf(filepath=str(glb),import_pack_images=True)
rig, = [o for o in s.objects if o.type == 'ARMATURE']
helper = bpy.data.objects.get("Icosphere")
if helper and any(b.custom_shape == helper for b in rig.pose.bones):
    for b in rig.pose.bones:
        b.custom_shape = None
    bpy.data.objects.remove(helper, do_unlink=True)
mesh, = [o for o in s.objects if o.type == 'MESH']
anim = rig.animation_data
for track in list(anim.nla_tracks):
    anim.nla_tracks.remove(track)
anim.action = bpy.data.actions['Walk_root']
for act in list(bpy.data.actions):
    if act != anim.action:
        bpy.data.actions.remove(act)
for curve in anim.action.fcurves:
    for key in curve.keyframe_points:
        key.co_ui.x += 1
    curve.update()
s.frame_start, s.frame_end = 1, 18
s.frame_set(1)
target = Vector((0,10,36))
bpy.ops.object.camera_add(location=(240,-112,92))
s.camera = bpy.context.object
s.camera.rotation_euler = (target-s.camera.location).to_track_quat('-Z','Y').to_euler()
s.camera.data.type = 'ORTHO'
s.camera.data.ortho_scale = 354
s.world = bpy.data.worlds.new('Sky')
s.world.color = (.49,.63,.78)
bpy.ops.object.light_add(type='SUN',location=(100,-100,200))
sun = bpy.context.object
sun.rotation_euler = (target-sun.location).to_track_quat('-Z','Y').to_euler()
sun.data.energy = 2.5
image, = bpy.data.images
if not any(n.type == 'TEX_IMAGE' and n.image == image and n.outputs[0].is_linked
           for m in mesh.data.materials for n in m.node_tree.nodes):
    raise ValueError('material')
if image.packed_file.data != (base/"Image.png").read_bytes():
    raise ValueError("packed texture mismatch")
print('Walk',anim.action.frame_range[:],len(mesh.data.vertices),len(rig.data.bones),
      image.size[:],hashlib.sha256(image.packed_file.data).hexdigest())
bpy.ops.wm.save_as_mainfile(filepath=str(base/'Fox.blend'), copy=True)
anim.nla_tracks.new().strips.new('conflict',1,anim.action)
bpy.ops.wm.save_as_mainfile(filepath=str(base/'Conflict.blend'), copy=True)
