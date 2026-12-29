"""Headless Blender integration gate on an animated carrier with an existing key."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare import prepare
from bake import basis

scene = bpy.context.scene
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12)
obj = bpy.context.object
for face in obj.data.polygons:
    face.use_smooth = True
patch = [f.index for f in obj.data.polygons if f.center.y < -.93 and f.center.x > 0]
assert patch
for i in patch:
    obj.data.polygons[i].use_smooth = False
obj.data.update()
obj.shape_key_add(name='Basis')
old = obj.shape_key_add(name='Original')
old.data[0].co.z += .01
for f, x in [(1,0.), (5,0.), (9,.25), (16,.25)]:
    obj.location.x = x
    obj.keyframe_insert('location', frame=f)
    old.value = x
    old.keyframe_insert('value', frame=f)
scene.frame_set(6)
source = basis(obj)
action = obj.data.shape_keys.animation_data.action
profile = json.loads((HERE/'capabilities.json').read_text())
assert prepare(obj, profile) == (None, {})
profile['elastic'].update(enabled=True, centers=[[0,-.9,0]])
opts = dict(carrier=obj, frames=range(1,17), python=sys.argv[-1])
a, _ = prepare(obj, profile, **opts)
profile['surface'].update(enabled=True, materials={'0': {'faces': patch}})
b, audit = prepare(obj, profile, **opts)
assert set(audit['eligible']) == set(patch)
assert all(b.data.polygons[i].use_smooth and not a.data.polygons[i].use_smooth for i in patch)
profile['elastic']['enabled'] = False
only_surface, _ = prepare(obj, profile)
assert np.array_equal(basis(only_surface), source)
assert len(only_surface.data.shape_keys.key_blocks) == 2
assert scene.frame_current == 6
assert len(obj.data.shape_keys.key_blocks) == 2 and len(action.fcurves) == 1
assert action == obj.data.shape_keys.animation_data.action
assert np.array_equal(source, basis(obj))
assert a.data.shape_keys.animation_data.action != action
assert a.animation_data.action == obj.animation_data.action
diff = []
for f in opts['frames']:
    scene.frame_set(f)
    graph = bpy.context.evaluated_depsgraph_get()
    def xyz(o):
        return np.array([v.co[:] for v in o.evaluated_get(graph).data.vertices])
    x, y = xyz(obj), xyz(a)
    assert np.array_equal(y, xyz(b))
    assert a.matrix_world == obj.matrix_world
    assert a.data.shape_keys.key_blocks['Original'].value == old.value
    diff.append(np.linalg.norm(y-x,axis=1).max())
assert diff[0] == 0 and max(diff) > .001
print('Bake PASS', len(diff), max(diff))
