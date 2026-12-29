"""Run inside Blender on a fresh REC-05 scene."""
import sys,hashlib,shutil,json
from pathlib import Path
h,d,w,y=map(Path,sys.argv[-4:])
z=y/'extracted'
sys.path.insert(0,str(z))
from integrate import install,s,b
here=Path(__file__).parent
assert not (h/'Scene.blend').exists()
assert hashlib.sha256((y/'E2-Delta.zip').read_bytes()).hexdigest()=='77d7007fde70cb2121bb6ea80d1290d250c9d0449478d735147bcfa620c4aba4'
assert json.loads((z/'maps.json').read_text())['B']==json.loads((here.parent/'r54d3/evidence/maps.json').read_text())['B']
install('V3')
s['Final']='V3 Cinematic Luxury'
s['Motion']='G30 / F / B / Hair E / Fabric D'
assert s['Bounce']==4 and s['Vertical Bounce']==3  # G30 already bakes the vertical correction
s['Graphics']='MG-B'
s.render.filepath='//render/plate_'
s.cycles.device='GPU'
p=json.loads((here/'presets/profiles.json').read_text())['high']
s.cycles.samples=p['samples']
s.cycles.use_adaptive_sampling=True
s.cycles.adaptive_min_samples=p['minimum']
s.cycles.adaptive_threshold=p['threshold']
s.cycles.use_denoising=True
s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL'
s.frame_set(1)
for a in [*b.data.images,*b.data.sounds]:
    source=Path(b.path.abspath(a.filepath))
    dest=h/('textures' if source.suffix.lower()=='.png' else '.')/source.name
    dest.parent.mkdir(exist_ok=True)
    if not dest.exists():shutil.copyfile(source,dest)
    a.filepath='//'+dest.relative_to(h).as_posix()
assert not b.data.libraries
assert 'FINISHED' in b.ops.wm.save_as_mainfile(filepath=str(h/'Scene.blend'),compress=True,relative_remap=False)
