"""Execute in an empty bpy process with this directory on sys.path."""
import bpy
from material03 import apply
from qc03 import graph_hash, snapshot


def smoke():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.use_scripts_auto_execute = False
    bpy.ops.mesh.primitive_plane_add()
    ob = bpy.context.object
    uv = ob.data.uv_layers.active.name
    for i in range(2):
        ob.data.materials.append(None)
        slot = ob.material_slots[i]
        slot.link = 'OBJECT'
        slot.material = bpy.data.materials.new('base')
        for role in ('BaseMap', 'SpecularMask', 'NormalMap'):
            n = slot.material.node_tree.nodes.new('ShaderNodeTexImage')
            n.label = role
            n.image = bpy.data.images.new(role, 8, 8)
            if role != 'BaseMap':
                n.image.colorspace_settings.name = 'Non-Color'
    slots = {0: (0, 1), 1: (0, 1)}
    before = snapshot(ob)
    original = [slot.material for slot in ob.material_slots]
    try:
        apply(ob, {0: (0, 1), 1: (1, 0)}, 'B', uv=uv)
    except ValueError:
        assert original == [slot.material for slot in ob.material_slots]
    else:
        raise AssertionError('accepted invalid second slot')
    for variant in ('B', 'C'):
        apply(ob, slots, variant, uv=uv)
        first = graph_hash(ob.active_material)
        types = [n.type for n in ob.active_material.node_tree.nodes]
        assert 'SHADERTORGB' not in types and 'ADD_SHADER' not in types
        assert ('BUMP' in types) == (variant == 'C')
        assert 'BSDF_PRINCIPLED' in types
        for n in ob.active_material.node_tree.nodes:
            if n.type == 'TEX_NOISE':
                assert n.noise_dimensions == '1D' and n.inputs['W'].is_linked
        apply(ob, slots, variant, uv=uv)
        assert first == graph_hash(ob.active_material)
        apply(ob, slots)
        assert original == [slot.material for slot in ob.material_slots]
        assert before == snapshot(ob)
    print('HAIR-03 native smoke PASS')


if __name__ == '__main__':
    smoke()
