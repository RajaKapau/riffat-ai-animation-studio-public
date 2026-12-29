"""Save the chosen native action in a new .blend beside the delivered file."""
from pathlib import Path
import sys,bpy as b,json
code=sys.argv[sys.argv.index('--')+1]
here=Path(__file__).resolve().parent
cfg=json.loads((here/'profiles/bentham.json').read_text())
scene=b.context.scene
rig=scene.objects[cfg['rig']]
if code not in ('A','B','C','D','Custom'):raise ValueError(code)
name='R5.2 • '+code
dest=Path(b.data.filepath).with_name('Variant-'+code+'.blend')
if dest.exists():raise FileExistsError(dest)
rig.animation_data.action=b.data.actions[name]
scene.frame_set(1)
b.context.view_layer.update()
assert all(scene[k]==v for k,v in cfg['baseline'].items())
b.ops.wm.save_as_mainfile(filepath=str(dest),relative_remap=False,compress=True)
