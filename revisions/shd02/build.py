import sys
from pathlib import Path
import bpy
from recover import read
from plates import load
from shader import apply

def build(root,k):
    if k not in ('B','C'):
        raise ValueError(k)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s,obj=load(root/'A.blend',read(root/'mapping.json'))
    apply(obj,read(root/('regional.json' if k=='C' else 'profile.json')),k)
    if bpy.utils.blend_paths(absolute=True,packed=False):
        raise ValueError('external files')
    bpy.ops.wm.save_as_mainfile(filepath=str(root/(k+'.blend')),compress=True)

if __name__=='__main__':
    build(Path(sys.argv[1]).resolve(),sys.argv[2])
