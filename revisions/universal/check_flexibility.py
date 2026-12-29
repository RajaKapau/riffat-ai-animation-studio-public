"""Check reproducible high-level bakes on an animated, pinned Blender shell. No render."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare import prepare
from bake import basis


def check():
    scene = bpy.context.scene
    scene.render.fps = 30
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12)
    obj = bpy.context.object
    # Only the primary motion is authored.
    for f, x, z, angle in [(1, 0, 0, 0), (6, 0, 0, 0), (13, .35, -.1, .4),
                           (23, -.25, .3, -.3), (34, 0, 0, 0), (45, 0, 0, 0)]:
        obj.location = x, 0, z
        obj.rotation_euler.z = angle
        obj.keyframe_insert('location', frame=f)
        obj.keyframe_insert('rotation_euler', frame=f)
    original = basis(obj)
    group = obj.vertex_groups.new(name='Attachment')
    pins = np.clip((original[:, 1]+.5)*2, 0, 1)
    for i, value in enumerate(pins):
        group.add([i], float(value), 'REPLACE')
    config = json.loads((HERE/'capabilities.json').read_text())
    config['elastic'].update(enabled=True, centers=[[0, -.9, 0]], anchor_group=group.name)
    frames = range(1, 46)
    options = dict(carrier=obj, python=sys.argv[-1], frames=frames)
    previous = 0
    for level in (7, 8, 9, 10):
        config['elastic']['parameters']['elastic_flexibility'] = level
        a, b = [prepare(obj, config, **options)[0] for _ in range(2)]
        diffs = []
        for frame in frames:
            scene.frame_set(frame)
            graph = bpy.context.evaluated_depsgraph_get()
            def coords(o):
                return np.array([point.co[:] for point in o.evaluated_get(graph).data.vertices])
            x = coords(a)
            np.testing.assert_array_equal(x, coords(b))
            np.testing.assert_array_equal(x[pins == 1], original[pins == 1])
            assert obj.matrix_world == a.matrix_world == b.matrix_world
            diffs.append(x-original)
        assert obj.data.shape_keys is None
        np.testing.assert_array_equal(basis(obj), original)
        rms = np.sqrt(np.mean(np.square(diffs)))
        assert rms > previous
        previous = rms
        print('PASS', level, 'frames', len(frames), 'RMS per component', rms)


if __name__ == '__main__':
    check()
