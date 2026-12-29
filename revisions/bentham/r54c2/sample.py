"""Blender CPU benchmark only. Do not save over the production scene."""
from pathlib import Path
import sys,time
import bpy as b
folder,mode,scale,n,*frames=sys.argv[sys.argv.index('--')+1:]
w=Path(folder);dest=w/mode;dest.mkdir(exist_ok=True)
if mode.startswith('old'):
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r54c1'))
    import build
    build.direct(w,'BC',True)
s=b.context.scene
s.render.resolution_percentage=int(scale)
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.cycles.device='CPU'
if int(n):
    s.cycles.samples=int(n);s.cycles.use_adaptive_sampling=False;s.cycles.use_denoising=False
s.render.use_persistent_data=True
print('BENCH',s.cycles.samples,s.cycles.use_adaptive_sampling,s.cycles.use_denoising,flush=True)
for f in frames:
    start=time.monotonic()
    s.frame_set(int(f));s.render.filepath=str(dest/f'{int(f):04d}.png')
    b.ops.render.render(write_still=True)
    print('SECONDS',f,round(time.monotonic()-start,3),flush=True)
