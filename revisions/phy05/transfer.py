"""Topology checks and binding of a calibrated paired proxy to a rig-local surface."""
from scipy.spatial import cKDTree
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components
from base import np, p3, f, qc


def edges(tri):
    pairs=np.vstack([tri[:,[i,i-1]] for i in range(3)])
    return np.unique(np.sort(pairs,axis=1),axis=0,return_counts=True)


def binding(m,side,x,tri,pin):
    """Connect each rest vertex to a triangle on a convex proxy by normalized ray."""
    e,count=edges(tri)
    graph=csr_matrix((np.ones(len(e)),e.T),shape=(len(x),len(x)))
    if not pin.any() or pin.all() or (count!=2).any() or connected_components(graph,directed=False)[0]!=1:
        raise ValueError('require one closed region with attachment group')
    origin=(x.min(0)+x.max(0))/2
    local=x-origin
    if (np.linalg.det(local[tri])<=0).any():
        raise ValueError('require oriented star-shaped region')
    ids=m.ids[side]
    scale=np.ptp(x,axis=0)/np.ptp(m.bind[ids],axis=0)
    src=m.shells[side]
    inv=np.linalg.inv(m.bind[src]-m.centers[side])
    weights=np.zeros((len(x),len(ids)))
    for begin in range(0,len(x),512):
        ray=local[begin:begin+512]/scale
        factors=ray@inv
        valid=(factors.min(2)>=-1e-8)
        if not valid.any(0).all():
            raise ValueError('missing interpolation support')
        face=valid.argmax(0)
        rows=np.arange(len(ray))
        w=np.maximum(factors[face,rows],0)
        weights[(begin+rows)[:,None],src[face]-ids[0]]=w/w.sum(1,keepdims=True)
    weights[pin]=0
    center=int(np.argmin(np.linalg.norm(local/scale-(m.bind[f.center(m,side)]-m.centers[side]),axis=1)))
    if pin[center]:
        raise ValueError('center cannot be pinned')
    return weights,scale,origin,center


def region(m,side,x,tri,pin,d):
    w,scale,o,c=binding(m,side,x,tri,pin)
    delta=(w@d[:,m.ids[side]])*scale
    # Uniform radial degree of freedom on the mobile part for volume projection.
    ref=p3.prev.old.ref
    target=ref._volumes(x[None],o[None],[tri])
    mode=np.broadcast_to((x-o)*(~pin)[:,None],delta.shape)
    delta=ref._correct(x[None],target,o[None],[tri],[mode],delta)
    posed=x+delta
    volume=ref._volumes(posed,o[None],[tri])
    result=surface(x,posed,tri)
    result.update(volume_error_pct=abs(volume/target-1).max()*100,
                  pin_mm=1000*np.linalg.norm(delta[:,pin],axis=2).max(),
                  inversions=int((np.linalg.det(posed[:,tri]-o)<=0).sum()),
                  center=c,vertices=len(x),pins=int(pin.sum()),scale=scale,
                  rest_ml=float(target.item()*1e6))
    if result['inversions'] or result['pin_mm']>1e-7 or result['volume_error_pct']>1e-5:
        raise ValueError(result)
    return delta,result


def surface(x,posed,tri):
    (i,j)=edges(tri)[0].T
    norm=lambda a:np.linalg.norm(a,axis=-1)
    strain=abs(norm(posed[:,i]-posed[:,j])/norm(x[i]-x[j])-1)
    if not np.isfinite(strain).all() or strain.max()>.41:
        raise ValueError(f'target strain rejected {strain.max()}')
    return dict(max_strain_pct=100*strain.max(),p99_strain_pct=100*np.percentile(strain,99))


def costume(bind,d,cloth,faces):
    """Registered outer panels. Match rest XY, follow tangents, project against front."""
    front=np.flatnonzero(bind[:,2]<np.median(bind[:,2]))
    dist,j=cKDTree(bind[front,:2]).query(cloth[:,:2])
    ids=front[j]
    if dist.max()>1e-6 or len(np.unique(ids))!=len(ids):
        raise ValueError('unsupported unregistered panel')
    clearance=bind[ids,2]-cloth[:,2]
    if clearance.min()<.0008:
        raise ValueError('insufficient rest clearance')
    e,n=edges(faces)
    seam=np.unique(e[n==1])
    out=d[:,ids].copy()
    state=np.zeros(len(ids))
    hits=0
    for row in out:
        goal=row[:,2].copy()
        state=.80*state+.20*goal
        state[seam]=goal[seam]
        limit=goal+clearance-.0008
        hits+=int(np.count_nonzero(state>limit))
        state=np.minimum(state,limit)
        row[:,2]=state
    gap=clearance+d[:,ids,2]-out[:,:,2]
    report=surface(cloth,cloth+out,faces)
    report.update(min_gap_mm=1000*gap.min(),contact_samples=hits,
                  penetration_mm=1000*max(0.,-gap.min()))
    return out,ids,report
