"""Run on a fresh R4 copy. Requires a new destination directory."""
from pathlib import Path
import sys,shutil,json
import bpy
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D))
from metadata import sha,index,load,resolve
from shader import shade
args=sys.argv[sys.argv.index('--')+1:]
root,out,game_path,profile_path=map(lambda x:Path(x).resolve(),args[:4])
game,profile=map(load,(game_path,profile_path))
assert profile['game']==game['id']
scene=bpy.context.scene
body=scene.objects[profile['mesh']]
assert body.data.uv_layers.active.name==profile['uv']
assert list(body.data.materials.keys())==list(profile['materials'])
files,mats=index(root)
templates={}
if len(args)>4:
    lib=Path(args[4]).resolve()
    assert sha(lib)==game['hybrid_sha256']
    with bpy.data.libraries.load(str(lib),link=False) as (a,b):
        b.materials=['SP - Body','SP - Hair']
    for mat in b.materials:
        templates[mat.name[5:]]=mat.node_tree.nodes[mat.name+' Shader']
out.mkdir(parents=True,exist_ok=False)
base=Path(bpy.data.filepath).parent
shutil.copytree(base/'tex',out/'tex')
for sound in bpy.data.sounds:
    if sound.filepath:shutil.copy2(bpy.path.abspath(sound.filepath),out)
record={}
for mat in body.data.materials:
    mi,role=profile['materials'][mat.name]
    name=profile['source']+'/'+mi
    paths={}
    if name in mats:
        params,refs=mats[name]
        paths=resolve(files,refs,game['maps'])
        old=next(n.image for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
        assert Path(old.filepath).name==paths['base'].name,(mi,old.filepath)
    record[mat.name]=dict(material=mi,role=role,maps={k:p.name for k,p in paths.items()})
    if role=='keep':continue
    assert name in mats
    assets={}
    for k,path in paths.items():
        dest=out/'tex'/path.name
        if not dest.exists():shutil.copy2(path,dest)
        assert sha(dest)==sha(path)
        img=next((i for i in bpy.data.images if i.filepath=='//tex/'+path.name),None)
        if not img:
            img=bpy.data.images.load(str(path),check_existing=False)
            img.filepath='//tex/'+path.name
        img.colorspace_settings.name='sRGB' if k=='base' else 'Non-Color'
        if k!='base':img.alpha_mode='CHANNEL_PACKED'
        assets[k]=img
    clip=any(n.type=='BSDF_TRANSPARENT' for n in mat.node_tree.nodes)
    g,surface=shade(mat,role,assets,params,game,profile['uv'],templates)
    if clip:
        cut=g.math('GREATER_THAN',g.image('base')[1],.38)
        surface=g.node('MixShader',cut,g.node('BsdfTransparent').outputs[0],surface).outputs[0]
    g.node('OutputMaterial',surface,name='Material Output')
    g.layout()
(out/'assignments.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n')
if templates:
    # Appended groups can retain absolute weak links to the developer library.
    for mat in b.materials:
        bpy.data.materials.remove(mat)
    for collection in (bpy.data.node_groups,bpy.data.images):
        for old in list(collection):
            if old.library_weak_reference and old.users:
                clone=old.copy()
                old.user_remap(clone)
                name=old.name
                collection.remove(old)
                clone.name=name
bpy.ops.wm.save_as_mainfile(filepath=str(out/'Scene.blend'),relative_remap=False,compress=True)
