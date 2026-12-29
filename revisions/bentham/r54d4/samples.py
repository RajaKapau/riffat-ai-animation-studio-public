"""Two low-sample Cycles checks per experimental Action with identical seeds."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from activate import *
w=Path(sys.argv[-2]);tag=sys.argv[-1]
install(w,tag)
assert s.render.engine=='CYCLES' and s.view_settings.view_transform=='AgX'
s.cycles.device='CPU'
s.cycles.samples=8
s.cycles.seed=17
s.cycles.use_adaptive_sampling=False
s.cycles.use_denoising=False
s.render.resolution_percentage=45
s.render.use_sequencer=False
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.color_depth='8'
for frame in (158,503):
    s.frame_set(frame)
    s.render.filepath=str(w/'cycles'/f'{tag}-{frame}.png')
    b.ops.render.render(write_still=True)
