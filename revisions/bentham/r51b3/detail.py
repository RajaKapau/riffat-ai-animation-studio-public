"""Diagnostic transforms only. Never saves the scene."""
import bpy as b,sys,json,math
from mathutils import Vector
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from sizing import set_controls
cfg,folder,size,samples,shots,variants=sys.argv[sys.argv.index('--')+1:]
p=json.loads(Path(cfg).read_text())
c=p['refinement']
s=b.context.scene
o=s.objects[p['mesh']]
key=o.data.shape_keys.key_blocks[c['key']]
saved=s.camera
size=int(size)
s.render.use_persistent_data=True
s.cycles.device='CPU'
s.cycles.samples=int(samples)
s.cycles.adaptive_min_samples=4
s.cycles.adaptive_threshold=.035
s.render.use_sequencer=False
def render(i):
    for tag in variants:
        set_controls(s,p,bust_size=int(tag))
        b.context.view_layer.update()
        assert key.value==1 and [round(o.data.shape_keys.key_blocks['Atelier • Size '+i].value) for i in p['size']['anchors']]==[int(i==tag) for i in p['size']['anchors']]
        s.render.filepath=str(Path(folder).resolve()/f'{i}-{tag}.png')
        b.ops.render.render(write_still=True)
s.render.resolution_x=size
s.render.resolution_y=round(size*16/9)
s.render.use_border=s.render.use_crop_to_border=True
s.render.use_compositing=False
for frame,x,y in [(61,.36,.49),(575,.06,.46)]:
    s.render.border_min_x=x
    s.render.border_max_x=x+.4
    s.render.border_min_y=1-y-.265
    s.render.border_max_y=1-y
    s.frame_set(frame)
    render('QC'+str(frame))
