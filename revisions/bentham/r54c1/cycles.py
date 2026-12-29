"""Sparse CPU review with selected lenses and materials. Settings never saved."""
from pathlib import Path
import sys,bpy as b
w=Path(sys.argv[-1]);s=b.context.scene
s.render.resolution_percentage=30
s.render.use_persistent_data=True;s.render.image_settings.file_format='PNG'
s.cycles.samples=7;s.cycles.use_denoising=False;s.cycles.use_adaptive_sampling=False
s.cycles.device='CPU'
for f in [15,117,225,350,490,50,74,193,335,451]+list(range(16,24))+list(range(118,126))+list(range(226,234))+list(range(351,359)):
    s.frame_set(f);s.render.filepath=str(w/'cycles'/f'{f:04}.png')
    b.ops.render.render(write_still=True)
