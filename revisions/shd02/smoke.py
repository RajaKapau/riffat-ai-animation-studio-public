"""Exercise the material override and reset on an original, unanimated fixture."""
import bpy
from shader import apply,SCHEMA

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.mesh.primitive_cube_add()
obj=bpy.context.object
mat=bpy.data.materials.new('Canvas')
mat.use_nodes=True
node=mat.node_tree.nodes.new('ShaderNodeTexImage')
node.image=bpy.data.images.new('Swatch',width=8,height=8)
node.label='BaseMap'
bs=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
mat.node_tree.links.new(node.outputs[0],bs.inputs['Base Color'])
obj.data.materials.append(mat)
slot=obj.material_slots[0]
for role in ('leather','fabric','silk','iris'):
    p=dict(version=SCHEMA['version'],slots={'0':dict(role=role,gain=[1.05,.97,1])})
    for k in ('B','C'):
        apply(obj,p,k)
        assert slot.material!=mat and slot.link=='OBJECT'
        assert obj.data.materials[0]==mat
        assert any(n.type=='GROUP' for n in slot.material.node_tree.nodes)
        apply(obj,p,'A')
        assert slot.material==mat and slot.link=='DATA'
print('PASS 4 roles x 2 variants, exact DATA restoration')
