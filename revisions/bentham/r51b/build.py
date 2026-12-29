import bpy as b,json,sys,shutil
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parent))
from refine import install
cfg,out=map(Path,sys.argv[sys.argv.index('--')+1:])
p=json.loads(cfg.read_text())
src=Path(b.data.filepath).parent
assert not out.exists() and not out.resolve().is_relative_to(src)
o=b.data.objects[p['mesh']]
assert list(o.data.materials.keys())==list(p['materials'])
install(o,p['refinement'])
out.mkdir(parents=True)
for path in set(b.utils.blend_paths()):
    assert path.startswith('//') and (src/path[2:]).resolve().is_relative_to(src)
    to=out/path[2:]
    to.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(src/path[2:],to)
b.ops.wm.save_as_mainfile(filepath=str(out.resolve()/'Scene.blend'),relative_remap=False,compress=True)
