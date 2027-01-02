"""Numerical recovery tail only. Prove recorded 120 Hz prefix unchanged."""
from pathlib import Path
import json,sys
import numpy as np
from full import setup,configure,settings,law,benchmark,simulate,topology,project
from strain import constraints,project_edges
from measure import norm


def settle(root,key,seconds=3):
    profile,g,idx,x=setup(root)
    p=configure(profile,settings(key))
    h,b=benchmark(120,np.array(p['pivot']))
    def extend(track):
        return np.concatenate((track,np.repeat(track[-1:],seconds*120,axis=0)))
    d,t,q=simulate(g,p,extend(h),extend(b),120,True,root/'rod.so',profile_law=law)
    old=np.load(root/f'{key}120.npz')
    for a,name in zip((d,t,q),('guide','theta','contacts')):
        np.testing.assert_array_equal(a[:len(h)],old[name])
    state=constraints(x,topology(root,p,idx),g,p)
    extra=project_edges(project(g,d[len(h)+3::4],t[len(h)+3::4],p),state)
    frames=np.concatenate([np.load(root/(key+'120.npy'))[102:],extra])
    out=[]
    for group in g:
        peak=norm(frames[:,group['ids']]).max(1)*1000
        high=np.flatnonzero(peak>=5)
        out.append(dict(id=group['label'],recovery_s=None if peak[-1]>=5 else
                        (int(high[-1]+1)/30 if len(high) else 0),end_mm=float(peak[-1])))
    return dict(extra_seconds=seconds,exact_prefix=True,groups=out,
                max_mm=(norm(frames).max(1)*1000).tolist())


if __name__=='__main__':
    root=Path(sys.argv[1])
    data={key:settle(root,key) for key in ['C1','C2','C3']}
    (root/'settle.json').write_text(json.dumps(data,indent=2))
