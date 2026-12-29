"""Offline multiframe garment fitting. No change to the body, UV, base coordinates or weights."""
import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from scipy.optimize import minimize

def edges(t):
    return np.unique(np.sort(np.vstack([t[:,:2],t[:,1:],t[:,::2]]),1),axis=0)
def norm(x):
    return np.linalg.norm(x,axis=-1)
def skin(d,p,verts,frames):
    """Linear displacement maps for Blender armature skinning without preserve-volume."""
    i,j,w=d['weights'].T
    W=csr_matrix((w,(i.astype(int),j.astype(int))),shape=(len(d['base']),len(d['names'])))[verts]
    assert np.min(W.sum(axis=1))>.97
    transforms=p['world'][frames]@np.linalg.inv(d['rest'])
    return np.stack([(W@q[:,:3,:3].reshape(-1,9)/np.asarray(W.sum(axis=1))).reshape(-1,3,3) for q in transforms])

def tailor(d,p,actual,small,cal):
    face=d['tri']
    v=d['base']
    mask=np.isin(d['slots'],cal['slots']) & np.any(d['size'][face]!=0,axis=(1,2))
    ee=edges(face[mask])
    vs,idx=np.unique(ee.ravel(),return_inverse=True)
    # Include one ring so that boundary edges cannot be used as a free sink for strain.
    extra=edges(face[np.isin(face,vs).any(1)])
    ids=np.unique(extra)
    a,b=np.searchsorted(ids,extra).T
    active=np.isin(ids,vs)&np.any(d['size'][ids]!=0,axis=1)
    r=np.asarray(cal['poses'])-1
    maps=skin(d,p,ids,r)
    target=np.array([small[f,ids] for f in r],float)
    base=np.array([actual[f,ids]-p['root'][f,:3,3] for f in r],float)
    before=norm(target[:,a]-target[:,b])
    assert before.min()>1.e-6
    # Treat duplicated UV boundaries as neighbours in the rest configuration.
    twins=cKDTree(v[ids]).query_pairs(cal['seam_radius'],output_type='ndarray')
    j,k=twins.T
    def evaluate(x):
        u=x.reshape(-1,3)*active[:,None]
        dr=np.einsum('tnij,nj->tni',maps,u)
        pts=base+dr
        diff=pts[:,a]-pts[:,b]
        length=norm(diff)
        threshold=cal['threshold']
        over=length-np.clip(length,before*(1-threshold),before*(1+threshold))
        weight=(.004/np.maximum(.001,before))**1.35
        loss=(over**2*weight).sum()
        force=diff*(weight*over/np.maximum(length,1e-10))[:,:,None]
        grad=np.zeros_like(u)
        def deposit(ix,val):
            for h in range(3):
                grad[:,h]+=np.bincount(ix,weights=val[:,h],minlength=len(ids))
        deposit(a,np.einsum('tnij,tni->nj',maps[:,a],force))
        deposit(b,np.einsum('tnij,tni->nj',maps[:,b],-force))
        for i1,i2,factor in ((a,b,cal['elastic']),(j,k,cal['stitch'])):
            delta=u[i1]-u[i2]
            loss+=factor*(delta**2).sum()
            deposit(i1,delta*factor)
            deposit(i2,-delta*factor)
        loss+=cal['anchor']*(u**2).sum()
        grad+=cal['anchor']*u
        return loss*.5,(grad*active[:,None]).ravel()
    result=minimize(evaluate,np.zeros(len(ids)*3),method='L-BFGS-B',jac=True,
        options=dict(maxiter=105,ftol=1.e-13,gtol=2.e-7))
    fit=np.zeros_like(v)
    u=result.x.reshape(-1,3)
    fit[ids]=u*np.minimum(1,cal['cap']/np.maximum(norm(u),1.e-9))[:,None]
    print('fit',len(ids),result.nit,result.message,norm(fit).max(),flush=True)
    return fit

def clearance(d,cal):
    from scipy.sparse.csgraph import connected_components
    t=d['tri'];v=d['base']
    n=len(v)
    graph=csr_matrix((np.ones(t.size),(t.ravel(),np.roll(t,1,axis=1).ravel())),shape=(n,n))
    group=connected_components(graph,directed=False)[1]
    x,y,z=v.T
    seam=group==group[cal['neckline_vertex']]
    seam=seam*np.clip((cal['neck_z']-z)/cal['neck_length'],0,1)*np.clip((cal['y']-y)/cal['neck_width'],0,1)
    hem=np.zeros_like(v)
    cloth=np.zeros(n,bool);cloth[t[d['slots']==cal['hem_material']]]=True
    r=(x/cal['hem_x'])**2+((y-cal['hem_y'])/cal['hem_band'])**2
    weight=np.clip((cal['hem_z']-z)/.025,0,1)*np.exp(-r)*cloth
    hem[:,2]=weight*cal['hem_height']
    return seam[:,None]*np.array(cal['neck_vector']),hem
