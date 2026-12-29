"""Reconstruct BVH intersection centres and test visibility from a fixed frontal position."""
from mathutils import Vector
from mathutils.bvhtree import BVHTree
import numpy as np
def dot(a,b):return np.einsum('ij,ij->i',a,b)
def hits(a,b):
    # Intersect each edge with the opposite plane, then retain interior points.
    e=b[:,1]-b[:,0]
    f=b[:,2]-b[:,0]
    n=np.cross(e,f)
    result=[]
    for k in range(3):
        p=a[:,k]
        m=a[:,(k+1)%3]-p
        denom=dot(n,m)
        u=dot(n,b[:,0]-p)/np.where(denom==0,1,denom)
        pt=p+m*u[:,None]
        v=pt-b[:,0]
        det=np.maximum(dot(n,n),1.e-30)
        i=dot(np.cross(v,f),n)/det
        j=dot(np.cross(e,v),n)/det
        mask=(denom!=0)&(u>=0)&(u<=1)&(i>=-1.e-5)&(j>=-1.e-5)&(i+j<1.00001)
        result.append((pt,mask))
    return result


def exposed(tree,v,t,g,h,mm):
    a,b=v[t[g]].astype(float),v[t[h]].astype(float)
    points=hits(a,b)+hits(b,a)
    count=sum(m.astype(int) for _,m in points)
    position=sum(p*m[:,None] for p,m in points)/np.maximum(count[:,None],1)
    center=Vector((.119,2.764,1.592))
    surfaces=tree if isinstance(tree,tuple) else (tree,)
    clear=[]
    for idx in np.flatnonzero(count>0):
        u=Vector(position[idx])-center
        if all(tr.ray_cast(center,u.normalized(),max(0,u.length-.00035))[0] is None for tr in surfaces):clear.append(idx)
    return [len(mm),int((count>0).sum()),len(clear),int((mm[clear]>1).sum()),round(float(mm[clear].max(initial=0)),4)]
