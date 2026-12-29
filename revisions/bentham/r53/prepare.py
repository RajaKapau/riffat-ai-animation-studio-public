"""Bake private numerical plans, separate from the portable Blender deliverable."""
from pathlib import Path
import sys,json,numpy as np
from physics import simulate
from fit import tailor,clearance
here=Path(__file__).resolve().parent
work,out,*args=map(Path,sys.argv[1:])
cfg=json.loads((args[0] if args else here/'profiles/bentham.json').read_text())
out.mkdir(exist_ok=False)
raw=work/'raw'
d=dict(np.load(raw/'data.npz'));p=dict(np.load(raw/'poses.npz'))
fps=json.loads((raw/'audit.json').read_text())['fps']
fit=np.load(args[1]) if len(args)>1 else tailor(d,p,np.load(work/'A/mesh.npy',mmap_mode='r'),np.load(raw/'five.npy',mmap_mode='r'),cfg['fit'])
seam,hem=clearance(d,cfg['clearance'])
np.savez(out/'layers.npz',tailor=fit,seam=seam,hem=hem)
for tag in cfg['presets']:
    q,b,w=simulate(d,p,cfg,fps,tag)
    assert np.isfinite(b).all()
    np.savez(out/(tag+'.npz'),names=list(q),rot=np.array(list(q.values())),bounce=b,
        mix=[w[k] for k in ('tailor','seam','hem')])
    print(tag,len(q),b.std(0),flush=True)
