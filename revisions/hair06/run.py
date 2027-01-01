"""bpy Python entry point. Work inside a private review directory."""
import json
import sys
from pathlib import Path
import bpy
from render06 import load
from builder import apply


def create(root,key):
    profile=json.loads((root/'profile.json').read_text())
    cfg=json.loads((root/'mapping.json').read_text())
    s,obj=load(root/'A.blend',cfg)
    apply(obj,profile,key)
    bpy.ops.wm.save_as_mainfile(filepath=str(root/(key+'.blend')),compress=True)


if __name__=='__main__':
    if sys.argv[2] not in ('B','C'):
        raise ValueError('A is immutable')
    create(Path(sys.argv[1]).resolve(),sys.argv[2])
