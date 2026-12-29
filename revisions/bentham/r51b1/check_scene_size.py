"""Portable reopen check. Run with Blender --disable-autoexec."""
from pathlib import Path
import bpy as b
s=b.context.scene
keys=s.objects['Bentham_mesh'].data.shape_keys.key_blocks
assert (s.render.resolution_x,s.render.resolution_y,s.render.resolution_percentage,s.render.fps,s.frame_start,s.frame_end)==(1080,1920,100,30,1,575)
assert s['Bounce']==4 and s['bust_size']==5 and s['bust_shape']==1
assert len(keys)==89 and keys['Tailoring • Support'].value==0
assert not b.data.libraries
paths=set(b.utils.blend_paths())
assert len(paths)==29
for name in paths:
    path=Path(b.path.abspath(name)).resolve()
    assert name.startswith('//') and path.is_relative_to(Path(b.data.filepath).parent) and path.is_file()
assert all(i.size[0]>0 for i in b.data.images if i.source=='FILE')
strip,=s.sequence_editor.sequences
assert strip.sound.filepath=='//waw 2.wav' and (strip.frame_start,strip.frame_final_end)==(1,576)
for size in [5,6,7,5]:
    s['bust_size']=size
    s.update_tag()
    b.context.view_layer.update()
    assert [keys[f'Atelier • Size {i}'].value for i in (6,7)]==[float(i==size) for i in (6,7)]
    assert keys['Atelier • Upper contour'].value==1 and s['Bounce']==4
print('Size controls 5,6,7,5 verified. Relative dependencies',len(paths))
