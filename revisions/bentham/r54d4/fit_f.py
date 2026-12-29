"""Re-solve D3 F from the evaluated B action, in the instantaneous carrier."""
from pathlib import Path
import sys
import numpy as np
from scipy.spatial import cKDTree
from soft import smooth, skin_delta
from elastic import excite, constrain
from dynamics import f_parameters,settings


def setup(d,w):
    g=dict(np.load(d/'geometry.npz'))
    q=dict(np.load(d/'surface.npz'))
    M=np.load(w/'pose.npy').astype(float)
    carrier=M[:,6]@np.linalg.inv(g['rest'][6])
    rot=carrier[:,:3,:3]
    ids=q['ids']
    X=np.load(w.parents[1]/'D3/B.npy','r')
    tri=g['tri']
    faces=tri[np.isin(tri,ids).any(1)]
    roi,t=np.unique(faces,return_inverse=True)
    t=t.reshape(-1,3)
    edges=np.unique(np.sort(np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[0,2]]]),axis=1),axis=0)
    ref=(X[:,roi]-carrier[:,None,:3,3])@rot
    ind=np.searchsorted(roi,ids)
    def skin(delta):
        return skin_delta(delta.copy(),ids,g['weights'],M,g['rest'])@rot
    v,b,a=g['weights'].T
    hand=np.bincount(v.astype(int),weights=a*np.isin(b,[162,163,164,165,166,225,226,227,228,229]))>.6
    near=np.array([cKDTree(row[hand]).query(row[ids[q['outer']]],distance_upper_bound=.03)[0].min() for row in X])
    return g,q,carrier,roi,ind,ref,t,edges,skin,smooth((.019-near)/.016)


if __name__=='__main__':
    d,w=map(Path,sys.argv[1:3])
    g,q,m,roi,ind,ref,t,edges,skin,prox=setup(d,w)
    x=ref[:,ind]
    approved=np.load(w.parents[1]/'D3/elastic.npz')
    assert np.array_equal(approved['ids'],q['ids'])
    fields=approved['basis']/.04
    signal=x[:,q['outer']].mean(1)
    co=excite(signal,m,30,prox,*f_parameters(settings({})))
    co,y=constrain(x,fields,co,skin,ind,ref,edges)
    assert abs(co).max()<.04 and np.max(abs(co/.04-approved['F']))>.01
    print('delta mm',np.percentile(np.linalg.norm(y,axis=2)*1000,[50,95,100]))
    np.save(w/'F-local.npy',x+y)
    np.savez_compressed(w/'integrated.npz',ids=q['ids'],basis=approved['basis'],F=co/.04)
