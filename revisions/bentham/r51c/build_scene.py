"""Build a portable review scene from the approved B.3 package or change its studio profile."""
from pathlib import Path
import hashlib,sys,shutil
import bpy as b
base=Path(__file__).resolve().parent
sys.path.insert(0,str(base))
from studio import apply,profile,rig
args=sys.argv[sys.argv.index('--')+1:]
dest=Path(args[0]).resolve()
src=Path(b.data.filepath).resolve()
assert not dest.exists() and not dest.is_relative_to(src.parent)
settings=profile('bars')
character=profile('bentham')
light=args[1] if len(args)>1 else settings['lighting']
s=b.context.scene
obj=s.objects[character['mesh']]
assert light in ('L01','L02','L03','L04')
assert list(obj.data.materials.keys())==list(character['roles'])
assert obj.data.uv_layers.active.name==character['uv']
assert s['bust_shape']==1 and s['Bounce']==4
assert obj.data.shape_keys.key_blocks['Tailoring • Support'].value==0
if hashlib.sha256(src.read_bytes()).hexdigest()==settings['source']:
    s['bust_size']=settings['baseline']['bust_size']
    s.update_tag()
    b.context.view_layer.update()
    apply(s,settings['shader'],light,settings['color'])
    s.cycles.samples=settings['samples']
    s.cycles.adaptive_threshold=.018
    s.cycles.use_denoising=False
elif s.world.get('studio_version')=='R5.1C':
    # Profile-only switch keeps shader edits and all shape drivers intact.
    key=rig(s,character,profile('lights')[light],character['profiles'][light])
    for mat in obj.data.materials:
        if mat.use_nodes and (n:=mat.node_tree.nodes.get('SP Direction')):
            for i,v in enumerate(key):n.inputs[i].default_value=v
else:raise ValueError('Expected approved B.3 or a generated R5.1C scene')
s.world['studio_version']='R5.1C'
s.world['studio_light']=light
s.frame_set(1)
assert obj.data.shape_keys.key_blocks['Atelier • Size 7'].value==1
assert not b.data.libraries
dest.mkdir(parents=True)
for name in set(b.utils.blend_paths()):
    asset=(src.parent/name[2:]).resolve()
    assert name.startswith('//') and asset.is_relative_to(src.parent) and asset.is_file()
    path=dest/asset.relative_to(src.parent)
    path.parent.mkdir(parents=True,exist_ok=True)
    shutil.copy2(asset,path)
s.render.filepath='//frames/Bentham-'
b.ops.wm.save_as_mainfile(filepath=str(dest/'Scene.blend'),relative_remap=False,compress=True)
