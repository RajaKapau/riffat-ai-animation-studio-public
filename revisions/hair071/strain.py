"""Local metric projection on the original mesh, retaining mapped attachment vertices."""
import numpy as np
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import splu


def constraints(x,faces,groups,p):
    if faces.ndim!=2 or faces.shape[1]!=3 or np.any((faces<0)|(faces>=len(x))):
        raise ValueError('invalid hair triangles')
    mask=np.zeros(len(x),bool)
    labels=np.full(len(x),-1)
    for i,g in enumerate(groups):
        ids=g['ids']
        labels[ids]=i
        if g['kind'] not in ('scalp','braid'):
            mask[ids]=g['u']>0
    # Share correction across UV seams of the same clump without welding the mesh.
    _,base,inv=np.unique(np.column_stack([x,labels]),axis=0,return_index=True,return_inverse=True)
    free=mask[base].copy()
    free[inv[~mask]]=False
    f=faces[mask[faces].any(1)]
    a,b,c=x[f].transpose(1,0,2)
    e=b-a
    v=c-a
    l=np.linalg.norm(e,axis=1)
    area=np.linalg.norm(np.cross(e,v),axis=1)
    if np.any(area<1e-14):
        raise ValueError('degenerate rest triangle')
    u=1/l
    h=l/area
    t=-(e*v).sum(1)*u*u*h
    # Gradients along a local orthonormal basis of each rest triangle.
    values=np.stack([-u,u,0*u,-t-h,t,h],axis=1)
    op=coo_matrix((values.ravel(),(np.repeat(np.arange(2*len(f)),3),
                   np.tile(inv[f],(1,2)).ravel())),shape=(2*len(f),len(base))).tocsr()
    grad=op[:,free]
    weight=diags(np.repeat(area,2))
    system=grad.T@weight@grad
    fidelity=.014
    solve=splu((system+diags(np.full(system.shape[0],fidelity))).tocsc())
    return base,inv,free,grad,op@x[base],(grad.T@weight).tocsr(),solve,fidelity


def project_edges(mesh,state,passes=3,tol=.055):
    base,inv,free,grad,rest,transpose,solver,fidelity=state
    result=np.zeros_like(mesh)
    for k,d in enumerate(mesh):
        if not d.any():
            continue
        target=d[base[free]].astype(float)
        current=target
        for _ in range(passes):
            F=(rest+grad@current).reshape(-1,2,3)
            # Polar projection using analytic eigenvalues of F F^T.
            a,b=F[:,0],F[:,1]
            aa=np.einsum('ij,ij->i',a,a)
            ab=np.einsum('ij,ij->i',a,b)
            bb=np.einsum('ij,ij->i',b,b)
            r=np.hypot(aa-bb,2*ab)
            lo=np.sqrt(np.maximum(1.e-16,.5*(aa+bb-r)))
            hi=np.sqrt(np.maximum(1.e-16,.5*(aa+bb+r)))
            low=np.clip(lo,1-tol,1+tol)/lo
            high=np.clip(hi,1-tol,1+tol)/hi
            m=(low+high)/2
            n=(high-low)/np.maximum(2*r,1e-15)
            projected=np.stack([(m+n*(aa-bb))[:,None]*a+(2*n*ab)[:,None]*b,
                                (m-n*(aa-bb))[:,None]*b+(2*n*ab)[:,None]*a],axis=1)
            current=solver.solve(transpose@(projected.reshape(-1,3)-rest)+fidelity*target)
        local=np.zeros((len(base),3))
        local[free]=current
        result[k]=local[inv]
    if not np.isfinite(result).all():
        raise ValueError('invalid metric projection')
    return result
