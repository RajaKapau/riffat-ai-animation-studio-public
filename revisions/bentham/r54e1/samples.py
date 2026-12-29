"""Isolated CPU character pass for final graphic composites, never save the scene."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from apply_bounce import apply,s,b
w=Path(sys.argv[-2]);tag=sys.argv[-1]
apply(w,tag)
assert s.render.engine=='CYCLES' and s.view_settings.view_transform=='AgX'
s.cycles.device='CPU'
s.cycles.samples=10
s.cycles.seed=17
s.cycles.use_denoising=False
s.cycles.use_adaptive_sampling=False
s.render.resolution_percentage=50
s.render.use_sequencer=False
s.render.film_transparent=True
s.objects["D2 • Open"].visible_camera=False
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.image_settings.color_depth='8'
for i in (16,110,334,503):
    s.frame_set(i)
    s.render.filepath=str(w/f'{tag}-{i}.png')
    b.ops.render.render(write_still=True)
