import bpy as b,sys,json,shutil,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from sizing import install
cfg,out=map(Path,sys.argv[sys.argv.index('--')+1:])
p=json.loads(cfg.read_text())
path=Path(b.data.filepath)
assert hashlib.sha256(path.read_bytes()).hexdigest()==p['source_scene']
assert not out.exists() and not out.resolve().is_relative_to(path.parent)
assert list(b.data.objects[p['mesh']].data.materials.keys())==list(p['materials'])
install(b.context.scene,p)
b.context.view_layer.update()
out.mkdir(parents=True)
for name in set(b.utils.blend_paths()):
    src=(path.parent/name[2:]).resolve()
    assert name.startswith('//') and src.is_relative_to(path.parent)
    to=out/name[2:]
    to.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(src,to)
b.ops.wm.save_as_mainfile(filepath=str(out.resolve()/'Scene.blend'),relative_remap=False,compress=True)
