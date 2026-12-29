"""Check packed preview independently in a clean Blender process."""
import bpy
import hashlib
from pathlib import Path

base = Path.cwd()
bpy.ops.wm.open_mainfile(filepath=str(base/'walk/packed.blend'), load_ui=False, use_scripts=False)
image, = bpy.data.images
rig, = [o for o in bpy.context.scene.objects if o.type == 'ARMATURE']
mesh, = [o for o in bpy.context.scene.objects if o.type == 'MESH']
if (image.packed_file.data != (base/'Image.png').read_bytes() or image.size[:] != (1024,1024)
        or rig.animation_data.action.name != 'Walk_root' or rig.animation_data.nla_tracks
        or bpy.utils.blend_paths(absolute=True,packed=True)
        or not any(n.type == 'TEX_IMAGE' and n.image == image and n.outputs[0].is_linked
                   for m in mesh.data.materials for n in m.node_tree.nodes)):
    raise ValueError('packed Fox')
print('PASS packed Walk_root PNG',hashlib.sha256(image.packed_file.data).hexdigest())
