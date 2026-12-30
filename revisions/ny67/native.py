"""Blender 5.x native keys. Requires a trusted, script-disabled scene."""
import bpy
import numpy as np


def channels(owner):
    action = bpy.data.actions.new(owner.name + ' | source clock')
    slot = action.slots.new(id_type=owner.id_type, name=owner.name)
    ad = owner.animation_data_create()
    if ad.action:
        raise ValueError('refusing to replace animation')
    ad.action = action
    ad.action_slot = slot
    strip = action.layers.new('Sampled').strips.new(type='KEYFRAME')
    bag = strip.channelbag(slot, ensure=True)

    def write(path, values, index=0):
        x = np.asarray(values)
        if not np.isfinite(x).all():
            raise ValueError('nonfinite animation')
        curve = bag.fcurves.new(data_path=path, index=index)
        keys = curve.keyframe_points
        keys.add(len(x))
        keys.foreach_set('co', np.column_stack([np.arange(len(x)), x]).astype('f').ravel())
        linear = bpy.types.Keyframe.bl_rna.properties['interpolation'].enum_items['LINEAR'].value
        keys.foreach_set('interpolation', np.full(len(x), linear, 'i'))
        curve.update()
    return write


def bind(scene, mesh, tracks, indices, weights):
    """Bind normalized vertex groups. Rest basis identity, meters, Z-up."""
    if mesh.vertex_groups or mesh.modifiers or bpy.context.preferences.filepaths.use_scripts_auto_execute:
        raise ValueError('expected unrigged input with script execution disabled')
    names = list(map(str, tracks['names']))
    rig = bpy.data.objects.new(mesh.name+' | motion', bpy.data.armatures.new(mesh.name))
    scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.mode_set(mode='EDIT')
    bones = []
    for name, point in zip(names, tracks['bind'], strict=True):
        bone = rig.data.edit_bones.new(name)
        if bone.name != name:
            raise ValueError('ambiguous bone name')
        bone.head = point
        bone.tail = point + [0, .06, 0]
        bones.append(bone)
    for bone, parent in zip(bones, tracks['parents'], strict=True):
        if parent >= 0:
            bone.parent = bones[parent]
    bpy.ops.object.mode_set(mode='OBJECT')
    rig.hide_render = True
    rig.hide_set(True)
    groups = [mesh.vertex_groups.new(name=name) for name in names]
    for i, j in zip(*np.nonzero(weights > 0)):
        k = indices[i, j]
        if k < 0:
            raise ValueError('missing influence')
        groups[k].add([int(i)], float(weights[i, j]), 'REPLACE')
    write = channels(rig)
    for attr, key, default in [('location', 'loc', (0, 0, 0)),
                               ('rotation_quaternion', 'quat', (1, 0, 0, 0))]:
        for name, sample in zip(names, tracks[key].swapaxes(0, 1), strict=True):
            path = rig.pose.bones[name].path_from_id(attr)
            for i, baseline in enumerate(default):
                if np.max(abs(sample[:, i]-baseline)) > 1e-7:
                    write(path, sample[:, i], i)
    mod = mesh.modifiers.new('PMX baked motion', 'ARMATURE')
    mod.object = rig
    return rig


def blendshapes(obj, layers, unit):
    """Sparse PMX bind displacements and signed weights, no intensity scaling."""
    base = obj.shape_key_add(name='Basis', from_mix=False)
    positions = np.empty((len(base.data), 3), 'f')
    base.data.foreach_get('co', positions.ravel())
    write = channels(obj.data.shape_keys)
    for layer in layers:
        ids = layer['ids']
        for name, displacement, weights in zip(layer['names'], layer['delta'],
                                               layer['strength'].T, strict=True):
            key = obj.shape_key_add(name=str(name), from_mix=False)
            x = positions.copy()
            x[ids] += displacement[:, [0, 2, 1]]*unit
            key.data.foreach_set('co', x.ravel())
            key.slider_min = min(0., weights.min())
            key.slider_max = max(1., weights.max())
            write(key.path_from_id('value'), weights)


def head_vectors(tree, directions):
    """Supply animated world vectors to the existing SDF node inputs."""
    write = None
    for node in list(tree.nodes):
        name = getattr(node, 'attribute_name', '')
        if name not in directions or not node.outputs['Vector'].is_linked:
            continue
        if write is None:
            write = channels(tree)
        vector = tree.nodes.new('ShaderNodeCombineXYZ')
        vector.label = name
        vector.location = node.location
        for link in list(node.outputs['Vector'].links):
            tree.links.new(vector.outputs[0], link.to_socket)
        for i, socket in enumerate(vector.inputs):
            write(socket.path_from_id('default_value'), directions[name][:, i])
    return write is not None
