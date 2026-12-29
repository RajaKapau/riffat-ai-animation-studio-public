"""Blender 4.3 worker. Only invoke through run.py."""
import json
import math
from pathlib import Path
import sys

import bpy
from bpy_extras.object_utils import world_to_camera_view


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


base = Path.cwd()
packing = sys.argv[-1] == 'pack'
path = base / ('source.blend' if packing else 'packed.blend')
need(not bpy.context.preferences.filepaths.use_scripts_auto_execute, 'autoexec')
bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
d = bpy.data
s = bpy.context.scene
need(len(d.scenes) == 1 and not d.libraries and not d.texts and not (s.sequence_editor and s.sequence_editor.sequences_all)
     and not s.use_nodes and not d.cache_files and not d.movieclips and not d.sounds
     and not d.volumes and not d.pointclouds, 'unsupported dependencies')
need(not bpy.utils.blend_paths(absolute=True, packed=True), 'external paths')
for image in d.images:
    need(image.source == 'FILE' and image.packed_file and min(image.size) > 0, 'texture')
for group in bpy.data.user_map():
    anim = getattr(group, 'animation_data', None)
    need(not anim or not anim.drivers, 'drivers')
cam = s.camera
need(cam and cam in list(s.objects) and cam.data.type in {'PERSP', 'ORTHO'}
     and not s.timeline_markers and len(s.view_layers) == 1, 'camera')
need(s.frame_start == 1 and 2 <= s.frame_end <= 120 and s.frame_step == 1
     and s.render.fps == 24 and s.render.fps_base == 1, 'frame range')
need(not s.rigidbody_world, 'physics cache')
for o in d.objects:
    need(o.type in {'ARMATURE', 'MESH', 'CAMERA', 'LIGHT'} and not o.particle_systems
         and not o.rigid_body and not o.soft_body and not o.constraints and
         o.instance_type == 'NONE' and all(m.type == 'ARMATURE' for m in o.modifiers),
         'unsupported physics or object')
rig, = [o for o in s.objects if o.type == 'ARMATURE']
meshes = [o for o in s.objects if o.type == 'MESH']
bones = {b.name for b in rig.data.bones if b.use_deform and b.length > 1e-5}
need(meshes and bones and rig.animation_data and rig.animation_data.action and
     not rig.animation_data.nla_tracks and rig.data.pose_position == 'POSE', 'rig')
action = rig.animation_data.action
need(action.frame_range[0] <= 1 and action.frame_range[1] >= s.frame_end and
     any(c.data_path.startswith('pose.bones[') and len(c.keyframe_points) >= 2
         for c in action.fcurves), 'bone animation')
for obj in meshes:
    mod, = obj.modifiers
    need(mod.object == rig and mod.show_render and mod.show_viewport and mod.use_vertex_groups
         and not mod.vertex_group and not mod.use_bone_envelopes and obj.data.polygons
         and not obj.hide_render and obj.visible_get() and obj.visible_camera, 'mesh')
    for v in obj.data.vertices:
        weights = [g.weight for g in v.groups if obj.vertex_groups[g.group].name in bones]
        need(abs(sum(weights) - 1) < .001 and all(0 <= w <= 1 for w in weights), 'weights')

r = s.render
r.engine = 'CYCLES'
s.cycles.device = 'CPU'
s.cycles.samples = 2
s.cycles.use_denoising = False
r.use_border = r.use_compositing = r.use_sequencer = r.use_motion_blur = False
r.resolution_x, r.resolution_y, r.resolution_percentage = 180, 320, 100
r.pixel_aspect_x = r.pixel_aspect_y = 1
r.image_settings.file_format = 'PNG'
r.use_file_extension = True
r.filepath = str(base) + '/'
margin = 1
delta = 0
for frame in range(1, s.frame_end + 1):
    s.frame_set(frame)
    graph = bpy.context.evaluated_depsgraph_get()
    view = cam.evaluated_get(graph)
    points = []
    for obj in meshes:
        ev = obj.evaluated_get(graph)
        for v in ev.data.vertices:
            p = ev.matrix_world @ v.co
            x, y, z = world_to_camera_view(s, view, p)
            need(all(map(math.isfinite, (x,y,z))) and view.data.clip_start < z < view.data.clip_end
                 and .03 <= x <= .97 and .03 <= y <= .97, 'framing')
            margin = min(margin, x, y, 1-x, 1-y)
            points.append(v.co.copy())
    if frame == 1:
        initial = points
    delta = max(delta, max((a-b).length for a,b in zip(initial, points, strict=True)))
need(delta > .0001, 'static deformation')
s.frame_set(1)
if packing:
    bpy.ops.file.pack_all()
    need('FINISHED' in bpy.ops.wm.save_as_mainfile(filepath=str(base/'packed.blend')), 'pack')
else:
    metrics = dict(blender=bpy.app.version_string, frames=s.frame_end, bones=len(bones),
                   vertices=len(points), min_margin=margin, max_displacement=delta)
    (base/'metrics.json').write_text(json.dumps(metrics))
    need('FINISHED' in bpy.ops.render.render(animation=True), 'render')
