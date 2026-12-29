"""Blender 4.3 adapter. Capture a rigid carrier and add local relative corrections on a copy."""
import numpy as np


def capture(scene, carrier, frames, bone=None):
    """Input local basis must match the mesh bind axes. Never silently remove scale."""
    import bpy
    old = scene.frame_current, scene.frame_subframe
    samples = []
    try:
        for frame in frames:
            scene.frame_set(frame)
            evaluated = carrier.evaluated_get(bpy.context.evaluated_depsgraph_get())
            m = evaluated.matrix_world.copy()
            if bone is not None:
                m = m @ evaluated.pose.bones[bone].matrix
            samples.append(np.array(m, float))
    finally:
        scene.frame_set(old[0], subframe=old[1])
    matrices = np.stack(samples)
    rot = matrices[:, :3, :3]
    if (not np.allclose(rot.transpose(0, 2, 1) @ rot, np.eye(3), atol=1e-5)
            or np.any(np.linalg.det(rot) <= 0)):
        raise ValueError('Carrier must be a rigid transform with positive determinant')
    return matrices[:, :3, 3], rot


def basis(obj):
    mesh = obj.data
    keys = mesh.shape_keys
    data = keys.reference_key.data if keys else mesh.vertices
    xyz = np.empty((len(data), 3), np.float32)
    data.foreach_get('co', xyz.ravel())
    return xyz


def bake_copy(obj, deformed, start=1):
    """Absolute Basis + correction coordinates, BEFORE modifiers. One frame per sample."""
    import bpy
    frames = np.asarray(deformed, dtype=np.float32)
    if (obj.type != 'MESH' or obj.mode != 'OBJECT' or frames.ndim != 3
            or frames.shape[1:] != (len(obj.data.vertices), 3) or not len(frames)
            or not np.isfinite(frames).all() or not isinstance(start, int)):
        raise ValueError('Expected finite frame x vertex x 3 coordinates in object mode')
    keys = obj.data.shape_keys
    if keys:
        anim = keys.animation_data
        if (not keys.use_relative or obj.show_only_shape_key or
                (anim and (anim.nla_tracks or anim.use_tweak_mode or
                           anim.action_blend_type != 'REPLACE' or anim.action_influence != 1))):
            raise ValueError('Use relative shape keys and a single full-strength action')
        if any(k.name.startswith('DEV02_') for k in keys.key_blocks):
            raise ValueError('Start from the unmodified source')
    out = obj.copy()
    out.data = obj.data.copy()
    if not keys:
        out.shape_key_add(name='Basis', from_mix=False)
    copied = out.data.shape_keys
    if copied == keys:
        raise RuntimeError('Could not isolate shape keys')
    ad = copied.animation_data_create()
    ad.action = ad.action.copy() if ad.action else bpy.data.actions.new('DEV02 local response')
    for index, xyz in enumerate(frames, start):
        key = out.shape_key_add(name=f'DEV02_{index}', from_mix=False)
        key.data.foreach_set('co', np.ascontiguousarray(xyz).ravel())
        curve = ad.action.fcurves.new(key.path_from_id('value'), action_group='DEV02')
        for t, weight in ((index-1, 0), (index, 1), (index+1, 0)):
            curve.keyframe_points.insert(t, weight).interpolation = 'LINEAR'
    out.name = obj.name + ' • DEV02'
    bpy.context.collection.objects.link(out)
    return out
