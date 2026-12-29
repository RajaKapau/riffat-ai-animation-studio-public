"""Measure size 5 dynamically at the same animation time for each candidate."""
import bpy as b,sys,numpy as np,json
from pathlib import Path
cfg=json.loads((Path(__file__).parent/'profiles/bentham.json').read_text())
work=Path(sys.argv[sys.argv.index('--')+1])
d=dict(np.load(work/'raw/data.npz'))
t=d['tri']
sel=t[np.any(d['size'][t]!=0,axis=(1,2))]
edges=np.unique(np.sort(np.vstack([sel[:,:2],sel[:,1:],sel[:,::2]]),1),axis=0)
s=b.context.scene
arm=s.objects[cfg['rig']]
o=s.objects[cfg['mesh']]
s['bust_size']=5
s.update_tag()
for tag in 'DBC':
    arm.animation_data.action=b.data.actions['R5.3 • '+tag]
    metrics=[]
    for f in range(s.frame_start,s.frame_end+1):
        s.frame_set(f)
        ev=o.evaluated_get(b.context.evaluated_depsgraph_get())
        out=np.empty(len(ev.data.vertices)*3,'f')
        ev.data.vertices.foreach_get('co',out)
        assert o.data.shape_keys.key_blocks[cfg['keys']['size']].value==0
        assert o.data.shape_keys.key_blocks['R5.3 • tailor'].value==0
        a=out.reshape(-1,3)
        metrics.append(np.linalg.norm(a[edges[:,0]]-a[edges[:,1]],axis=1))
    np.save(work/('size5-'+tag+'.npy'),metrics)
    print(tag,len(metrics),len(edges),flush=True)
