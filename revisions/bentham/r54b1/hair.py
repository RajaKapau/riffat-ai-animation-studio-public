"""Portable local-space mesh audit and joint-space skin transport. Units m in Blender and mm for local fields."""
import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components

def local_transform(g,p,carrier):
    j=g['names'].tolist().index(carrier)
    return p['root']@p['mats'][:,j]@np.linalg.inv(g['rest'][j])

def vertices(g,slots):
    return np.unique(g['tri'][np.isin(g['slots'],slots)])
def local_motion(g,P,X,h):
    raw=X[:,h].astype('d')
    return (((raw-P[:,None,:3,3])@np.linalg.inv(P[:,:3,:3]).transpose(0,2,1)-g['base'][h])*1000).astype('f')
def skin_matrix(g,p,H,h):
    """Map a pre-armature morph delta to carrier space on the actual animated pose."""
    v,b,w=g['weights'].T
    blend=csr_matrix((w,(v.astype(int),b.astype(int))),shape=(len(g['base']),len(g['names'])))[h]
    assert np.allclose(np.array(blend.sum(1)),1.,atol=1.e-4)
    basis=np.linalg.inv(H)[:,None]@p['root'][:,None]@p['mats']@np.linalg.inv(g['rest'])
    return np.stack([(blend@k[:,:3,:3].reshape(-1,9)).reshape(-1,3,3).astype('f') for k in basis])
def invert(A):
    a,b,c=(A[...,k,:] for k in range(3))
    m=np.cross(b,c)
    det=np.sum(a*m,axis=-1)
    if np.min(abs(det))<1e-4:raise ValueError('singular skinning')
    return np.stack([m,np.cross(c,a),np.cross(a,b)],axis=-1)/det[...,None,None]
def graph(g,h):
    remap=np.full(len(g['base']),-1)
    remap[h]=np.arange(len(h))
    t=remap[g['tri']]
    t=t[(t>=0).all(1)]
    e=np.unique(np.sort(np.vstack([t[:,(0,1)],t[:,(1,2)],t[:,(2,0)]]),axis=1),axis=0)
    a,b=e.T
    adj=csr_matrix((np.ones(len(e)),(a,b)),shape=(len(h),len(h)))
    return t,e,connected_components(adj,directed=False)[1]
def smoothstep(u):
    t=np.clip(u,0.,1.)
    return t*t*(3.-2.*t)
def stable(n,ranges):
    ok=np.zeros(n,bool)
    for a,b in ranges:ok[a-1:b]=True
    return ok
def profile(path):
    import json
    return json.loads(path.read_text())
