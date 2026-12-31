"""Linear blend skinning in carrier space for isolated mesh patches."""
import numpy as np


def capture(obj, arm, scene, unit, basis):
    mod = obj.modifiers[0]
    if (obj.data.shape_keys or obj.data.users != 1 or mod.use_deform_preserve_volume
            or mod.use_bone_envelopes or not mod.use_vertex_groups or mod.vertex_group
            or not mod.show_viewport or not mod.show_render or mod.use_multi_modifier):
        raise ValueError('require isolated linear skinning with vertex groups')
    names = {g.index: g.name for g in obj.vertex_groups if g.name in arm.data.bones
             and arm.data.bones[g.name].use_deform}
    used = sorted({g.group for v in obj.data.vertices for g in v.groups
                   if g.group in names and g.weight > 0})
    bones = [arm.pose.bones[names[i]] for i in used]
    if not bones or any(b.bone.bbone_segments != 1 for b in bones):
        raise ValueError('unsupported deform bones')
    weights = np.zeros((len(obj.data.vertices), len(bones)))
    column = {index: i for i, index in enumerate(used)}
    for v in obj.data.vertices:
        for g in v.groups:
            if g.group in column:
                weights[v.index, column[g.group]] = g.weight
    if not np.allclose(weights.sum(1), 1, atol=1e-5):
        raise ValueError('require normalized skin weights')
    weights /= weights.sum(1, keepdims=True)
    carrier = arm.pose.bones['Carrier']
    rest = [b.bone.matrix_local.inverted() @ carrier.bone.matrix_local for b in bones]
    matrices = []
    for frame in range(scene.frame_start, scene.frame_end+1):
        scene.frame_set(frame)
        inv = carrier.matrix.inverted()
        matrices.append([np.array(inv @ b.matrix @ r) for b, r in zip(bones, rest)])
    scene.frame_set(scene.frame_start)
    a = np.array(matrices)
    a[:, :, :3, :3] = basis.T @ a[:, :, :3, :3] @ basis
    a[:, :, :3, 3] = (a[:, :, :3, 3] @ basis)*unit
    return weights, a[:, :, :3]


def skin(x, weights, matrices):
    affine = np.einsum('vb,fbij->fvij', weights, matrices)
    linear = affine[..., :3]
    if not np.isfinite(affine).all() or np.any(np.linalg.det(linear) < 1e-5):
        raise ValueError('collapsed or reflected skin map')
    posed = np.einsum('fvij,vj->fvi', linear, x) + affine[..., 3]
    return posed, linear


def pre_skin(linear, delta):
    return np.linalg.solve(linear, delta[..., None])[..., 0]
