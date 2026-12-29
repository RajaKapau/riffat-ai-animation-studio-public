"""Run in Blender before check_scene.py, using a fresh extraction."""
from pathlib import Path
import bpy as b
s = b.context.scene
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,s.render.fps,s.frame_start,s.frame_end)==(1080,1920,100,30,1,575)
paths = set(b.utils.blend_paths())
root = Path(b.data.filepath).parent
assert len(paths) == 29 and not b.data.libraries
for path in paths:
    full = Path(b.path.abspath(path)).resolve()
    assert path.startswith('//') and full.is_relative_to(root) and full.is_file(), path
assert all(i.size[0]>0 for i in b.data.images if i.source=='FILE')
strip, = s.sequence_editor.sequences
assert strip.type == 'SOUND' and strip.sound.filepath == '//waw 2.wav'
keys = s.objects['Bentham_mesh'].data.shape_keys.key_blocks
assert s['Bounce']==4 and keys['Tailoring • Support'].value==0
key = keys['Atelier • Upper contour']
assert len(keys)==87 and abs(key.value-.65)<1e-6 and not key.mute
assert not key.vertex_group and key.relative_key==keys[0]
print('Candidate',key.name,key.value,'paths',len(paths),'sound',strip.frame_start,strip.frame_final_end)
