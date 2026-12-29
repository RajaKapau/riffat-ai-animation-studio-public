"""Rest-space linearized edge-strain regularizer for additive FK animation."""
import numpy as np
from scipy.sparse import csr_matrix

def edges(t):
    # Per triangle, so a shared edge counts once for each incident face.
    return np.sort(np.vstack([t[:,(i,(i+1)%3)] for i in range(3)]),axis=1)

def jacobian(data,ids,floor=.0005):
    # An infinitesimal turn acts on all vertices weighted to a joint or its
    # descendants. The common infinitesimal rotation cancels along each edge.
    x=data['base'].astype(float)
    a,b=edges(data['tri']).T
    d=x[a]-x[b]
    h=np.sum(d*d,axis=1)
    v,j,w=data['weights'].T
    parent=data['parent']
    skin=csr_matrix((w,(v.astype(int),j.astype(int))),shape=(len(x),len(parent)))
    ancestry=np.zeros((len(parent),len(ids)))
    pos={k:i for i,k in enumerate(ids)}
    for index in range(len(parent)):
        k=index
        for depth in range(len(parent)+1):
            if k<0:break
            if k in pos:ancestry[index,pos[k]]=1
            k=parent[k]
        else:raise ValueError('cycle')
    affect=skin@csr_matrix(ancestry)
    diff=(affect[a]-affect[b]).tocoo()
    r,c=diff.row,diff.col
    pivot=data['rest'][ids[c],:3,3]
    direction=np.cross(x[a[r]]-pivot,d[r])
    local=np.einsum('ij,ijk->ik',direction,data['rest'][ids[c],:3,:3])
    J=local*(diff.data/np.maximum(h[r],floor*floor))[:,None]
    return csr_matrix((J.ravel(),(np.repeat(r,3),(3*c[:,None]+np.arange(3)).ravel())),
                      shape=(len(a),3*len(ids)))

def project(data,ids,rv,limits,regularization):
    """Solve one SPD system with all frames as RHS. Smooth, fixed operator."""
    J=jacobian(data,ids)
    w=np.repeat(regularization,3)**.5
    M=(J.T@J).toarray()*w[:,None]*w[None,:]
    smoothed=np.linalg.solve(np.eye(len(w))+M,rv.reshape(len(rv),-1).T).T.reshape(rv.shape)
    # Preserve the calibrated cap, including through a collision envelope.
    return smoothed/np.maximum(1,np.linalg.norm(smoothed,axis=-1,keepdims=True)/limits[...,None])
