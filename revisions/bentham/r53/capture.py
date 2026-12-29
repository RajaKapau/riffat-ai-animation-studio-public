"""Sample final Blender meshes and underlying mapped motion. Uses the R5.2 adapter beside r53."""
import bpy as b,runpy,sys,json,numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent
cfg=json.loads((here/'profiles/bentham.json').read_text())
s=b.context.scene
tag,folder=sys.argv[sys.argv.index('--')+1:]
arm=s.objects[cfg['rig']]
if tag!='source':
    arm.animation_data.action=b.data.actions['R5.3 • '+tag]
s.frame_set(1)
sys.argv=[__file__,'--','.',folder]
env=runpy.run_path(str(here.parent/'r52/capture.py'))
arr=env['arr']
sh=s.objects[cfg['mesh']].data.shape_keys.key_blocks
print('Active',arm.animation_data.action.name,flush=True)
r=[]
for f in range(s.frame_start,s.frame_end+1):
    s.frame_set(f)
    r.append(arr(sh,'value',1).ravel())
np.save(Path(folder)/'values.npy',np.array(r))
print('lift',np.min(np.array(r)[:,80]),np.max(np.array(r)[:,80]),flush=True)
