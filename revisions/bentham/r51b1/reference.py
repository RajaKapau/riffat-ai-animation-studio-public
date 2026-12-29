"""Record independent per-frame signatures from the approved key on R5.1B."""
import sys,json,hashlib
from pathlib import Path
import bpy as b
import numpy as np

def array(items, field, size):
    a=np.empty(len(items)*size,'f')
    items.foreach_get(field,a)
    return a

def digest(*args):
    h=hashlib.sha256()
    for v in args:
        h.update(np.asarray(v,dtype='f').tobytes())
    return h.hexdigest()

def signature(s,o,arm,keys,count):
    return dict(mesh=digest(array(o.data.vertices,'co',3),o.matrix_world),
                bones=digest(array(arm.pose.bones,'matrix',16)),
                camera=digest(s.camera.matrix_world,s.camera.data.lens),
                expressions=digest(array(keys,'value',1)[:count]),
                lights=digest(*[v for x in s.objects if x.type=='LIGHT'
                                for v in (x.matrix_world,x.data.energy,x.data.color)]))

def record(p,out):
    s=b.context.scene
    o=s.objects[p['mesh']]
    keys=o.data.shape_keys.key_blocks
    keys[p['refinement']['key']].value=p['controls']['bust_shape']
    assert s['Bounce']==p['controls']['bounce'] and keys[p['refinement']['exclude']].value==0
    proof={}
    for f in range(s.frame_start,s.frame_end+1):
        s.frame_set(f)
        e=o.evaluated_get(b.context.evaluated_depsgraph_get())
        proof[str(f)]=signature(s,e,s.objects[p['rig']],keys,len(keys))
    out.write_text(json.dumps(proof,sort_keys=True)+'\n')

if __name__=='__main__':
    cfg,out=map(Path,sys.argv[sys.argv.index('--')+1:])
    record(json.loads(cfg.read_text()),out)
