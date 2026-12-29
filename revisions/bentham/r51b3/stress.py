"""Spot-check the highest strain poses and record the edge lengths and location."""
from pathlib import Path
import sys,json,numpy as np
import bpy as b
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r51b1'))
from sizing import data,coords,set_controls
from reference import array
cfg,out=map(Path,sys.argv[sys.argv.index('--')+1:])
p=json.loads(cfg.read_text())
s=b.context.scene
o=s.objects[p['mesh']]
pos,t,slots,_=data(o,p['refinement'])
keys=o.data.shape_keys.key_blocks
changed=np.logical_or.reduce([np.any(array(k.data,'co',3).reshape(-1,3)!=pos,axis=1) for k in list(keys)[-2:]])
sel=t[changed[t].any(1)]
edges=np.unique(np.sort(np.vstack([sel[:,[i,(i+1)%3]] for i in range(3)]),axis=1),axis=0)
report={}
for frame in (15,61,94,95,101,210,325,343,351,358):
    s.frame_set(frame)
    report[frame]={}
    for level in (5,6,7):
        set_controls(s,p,bust_size=level)
        b.context.view_layer.update()
        e=o.evaluated_get(b.context.evaluated_depsgraph_get())
        v=array(e.data.vertices,'co',3).reshape(-1,3)
        lengths=np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)
        if level==5:
            base=lengths
            continue
        diff=abs(lengths/np.maximum(base,1e-5)-1)*(base>1e-5)
        j=diff.argmax()
        data0=pos[edges[j]].mean(0)
        report[frame][level]=dict(edge=edges[j].tolist(),before=float(base[j]),after=float(lengths[j]),
            count=len(diff),over_20=int(sum(diff>.2)),over_30=int(sum(diff>.3)),peak=float(diff[j]),
            slot=np.unique(slots[np.isin(t,edges[j]).sum(1)==2]).tolist(),
            lateral=round(float(abs(data0[0])),4),height=round(float(data0[2]),4))
        if frame in [210,351]:print(frame,level,report[frame][level])
out.write_text(json.dumps(report,indent=2,ensure_ascii=False)+'\n')
