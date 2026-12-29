"""Blender-only negative QA from an already verified Pixiv base directory."""
import hashlib
from pathlib import Path
import runpy
import bpy

here=Path(__file__).resolve().parent
adapter=runpy.run_path(str(here/'salsa.py'))
src=Path.cwd()/'Salsa.blend'
if hashlib.sha256(src.read_bytes()).hexdigest()!=adapter['SCENE']:
    raise ValueError('source')
bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
s=bpy.context.scene
check=adapter['audit']
check(s,False)


def reject(obj,attr,new,reason):
    old=getattr(obj,attr)
    try:
        setattr(obj,attr,new)
        check(s,False)
    except ValueError as e:
        if str(e)!=reason:
            raise
        print('REJECT',attr,reason)
    else:
        raise RuntimeError('unexpected admission')
    finally:
        setattr(obj,attr,old)


reject(s.render,'fps',24,'Salsa dependencies')
reject(s.objects['Hair'].modifiers[0],'show_render',False,'Salsa mesh')
reject(s.objects['Face'].data.shape_keys.key_blocks[3],'name','Bad','expression')
mat=s.objects['Body'].data.materials[0]
tex=next(n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE')
reject(tex,'image',None,'Salsa texture')
reject(s.objects['Riffat.Pixiv'].animation_data.action,'name','other','Salsa rig')
check(s,False)
print('PASS original restored')
