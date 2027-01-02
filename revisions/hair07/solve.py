"""Run and repeat both guide solvers against the exact same private benchmark."""
import json
from pathlib import Path
import resource
import sys
import time

import numpy as np

from drive import benchmark
from engine import build,simulate,transfer,face_guard


def source(root):
    p=json.loads((root/'profile.json').read_text())
    a=np.load(root/'attrs.npz')
    idx=np.where(a['region']>=0)[0]
    x=np.load(root/'B-geom.npz')['x'][idx]
    path=root/'groom.npz'
    groups=build(x,a['region'][idx],a['root_tip'][idx],p,np.load(path) if path.exists() else None)
    return p,groups,idx


def run(root,key):
    p,g,idx=source(root)
    start=time.process_time()
    info={'groups':[{k:v for k,v in part.items() if k in ('length','width','kind','label','external')}
                    for part in g]}
    np.save(root/'bind.npy',np.stack([part['bind'] for part in g]))
    for hz in (120,60):
        H,D=benchmark(hz,np.array(p['pivot']))
        scale=hz//30
        args=(g,p,H,D,hz,key=='C',root/'rod.so')
        delta,theta,q=simulate(*args)
        again=simulate(*args)
        for a,b in zip((delta,theta,q),again):
            np.testing.assert_array_equal(a,b)
        disp=face_guard(g,transfer(g,delta[::scale],theta[::scale],key=="C"),p)
        np.testing.assert_array_equal(disp,face_guard(g,transfer(g,again[0][::scale],again[1][::scale],key=="C"),p))
        np.savez(root/f'{key}{hz}.npz',guide=delta,theta=theta,contacts=q)
        np.save(root/f'{key}{hz}.npy',disp)
        print(key,hz,'peak mm',np.linalg.norm(disp,axis=-1).max()*1000,'contacts',q.max(0),
              'end',np.linalg.norm(disp[-1],axis=-1).max()*1000,flush=True)
    info.update(cpu_s=time.process_time()-start,rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
    (root/f'{key}-solve.json').write_text(json.dumps(info,indent=2))


if __name__=='__main__':
    for k in sys.argv[2:]:
        run(Path(sys.argv[1]),k)
