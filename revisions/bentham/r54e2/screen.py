import sys,time,json
from pathlib import Path
y=Path(sys.argv[sys.argv.index('--')+1]);mode,tag=sys.argv[-2:]
here=Path(__file__).resolve().parent
base=y.parent/'R5.4E.1/extracted'
sys.path[:0]=[str(here),str(base)]
from apply_bounce import apply,s,b
apply(base,'G30')
if tag!='Base':
    from materials import style
    style(tag,y)
assert s.render.engine=='CYCLES' and s.view_settings.view_transform=='AgX' and s.view_settings.look=='AgX - High Contrast'
s.cycles.device='CPU'
s.cycles.samples=8 if mode=='low' else 24
s.cycles.seed=17
s.cycles.use_denoising=False
s.cycles.use_adaptive_sampling=False
s.render.resolution_percentage=30 if mode=='low' else 65
s.render.use_sequencer=False
s.render.film_transparent=True
s.objects['D2 • Open'].visible_camera=False
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.image_settings.color_depth='16'
timing=y/mode/f"{tag}.json"
times=json.loads(timing.read_text()) if timing.exists() else {}
for f in ([16,110,334,351,490,503] if mode=='low' else [16,110,503]):
    if (y/mode/f'{tag}-{f}.png').exists():
        assert str(f) in times
        continue
    s.frame_set(f)
    s.render.filepath=str(y/mode/f'{tag}-{f}.png')
    start=time.monotonic()
    b.ops.render.render(write_still=True)
    times[str(f)]=time.monotonic()-start
    (y/mode/f'{tag}.json').write_text(json.dumps(times))
