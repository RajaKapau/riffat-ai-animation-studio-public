"""Activate one temporary branch. Supply a new sibling name only to save a copy."""
import hashlib
import json
from pathlib import Path
import sys
import bpy

root=Path(__file__).resolve().parent
sys.path.insert(0,str(root))
from actor import warp, keys, s
from surface_action import install

def activate(path, tag):
    if bpy.app.version!=(4,3,2) or not __debug__:
        raise RuntimeError('Use Blender 4.3.2 with assertions enabled')
    if hashlib.sha256(path.read_bytes()).hexdigest()!='9b004742cfc61268cc7ef936f6f30559cb1473799c0e52d83820c55c0dab1bdf':
        raise ValueError('Expected recovered D2 Scene.blend')
    if tag in ('A','B','C'):
        warp(json.loads((root/'maps.json').read_text())[tag],tag)
    elif tag in ('E','F'):
        actions,_=install(root)
        keys.animation_data.action=actions[tag]
    else:
        raise ValueError('Select exactly one of A, B, C, E, F')
    s['D3 review']=tag
    s.frame_set(1)
    bpy.context.view_layer.update()
    print('D3 preview',tag,flush=True)

if __name__=='__main__':
    path=Path(bpy.data.filepath)
    tag,*dest=sys.argv[sys.argv.index('--')+1:]
    if dest and (len(dest)!=1 or not dest[0].endswith('.blend') or path.with_name(dest[0]).exists()):
        raise ValueError('Supply an unused .blend filename only')
    activate(path,tag)
    if dest:
        bpy.ops.wm.save_as_mainfile(filepath=str(path.with_name(dest[0])),compress=True)
