"""blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python smoke.py"""
import sys
from pathlib import Path
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from blender02 import write
from sculpt import construct
from fixtures import blueprint

bp = blueprint('medium')
bp['scalp']['primary_direction'] = [0,.35,1]
bp['locks'] = bp['locks'][:1]
doc = dict(blueprint=bp, radii=[.75,.84,1], fit={
    'L0-00': dict(group='front',parent='cap',axis=[1,0,0],diameters=[[0,.2,.2],[1,1,1]])
})
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.object.armature_add()
arm = bpy.context.object
arm.data.bones[0].name = bp['scalp']['attachment']
dst = bpy.data.collections.new('Verification')
bpy.context.scene.collection.children.link(dst)
mat = bpy.data.materials.new('Preview')
items = write(doc,'C',dst,arm,lambda obj,p:mat,mat)
assert len(items) == len(construct(doc))+1
assert all(o.parent == arm and o.parent_bone == 'Head' for o in items)
assert items[0].data.materials[0] == mat
print('HAIR-02 writer OK')
