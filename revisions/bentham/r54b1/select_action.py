"""Save a standalone selection alongside Scene.blend, without changing the distributed scene."""
from pathlib import Path
import sys,json,bpy as b
profile=json.loads((Path(__file__).parent/'profiles/source.json').read_text())
tag=sys.argv[sys.argv.index('--')+1]
if tag not in ('A','B','C','D','E'):raise ValueError(tag)
dest=Path(b.data.filepath).with_name('Candidate-'+tag+'.blend')
if dest.exists():raise FileExistsError(dest)
s=b.context.scene
assert all(s[k]==v for k,v in profile['baseline'].items())
s.objects[profile['rig']].animation_data.action=b.data.actions['R5.4B.1 • '+tag]
s.frame_set(1)
b.context.view_layer.update()
b.ops.wm.save_as_mainfile(filepath=str(dest),relative_remap=False,compress=True)
