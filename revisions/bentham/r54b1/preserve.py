"""Constraint projections without authoring any permanent weights or topology."""
import ctypes as ct
import numpy as np
from scipy.ndimage import gaussian_filter1d
from hair import smoothstep
from guides import sectors

def preserve(x,e,target,c,lib):
    u,idx,inv=np.unique(x,axis=0,return_index=True,return_inverse=True)
    inv=inv.ravel()
    a=np.unique(np.sort(inv[e],axis=1),axis=0)
    length=np.linalg.norm(u[a[:,0]]-u[a[:,1]],axis=1)
    a=np.ascontiguousarray(a[length>1.e-3],np.int32)
    length=np.ascontiguousarray(length[length>1.e-3],'f')
    weight=np.ascontiguousarray(sectors(u,c)[-1],'f')
    barrier=np.ascontiguousarray(smoothstep((-u[:,1]-38)/28)*weight,'f')
    eye=np.array(c['barrier'],'f')
    assert len(eye)==6 and u.shape[1]==target.shape[2]==3
    out=np.ascontiguousarray(u+target[:,idx],dtype='f')
    solve=ct.CDLL(str(lib)).relax
    solve.argtypes=[ct.c_int]*4+[ct.c_void_p]*6
    solve.restype=None
    solve(len(out),len(u),len(a),c['iterations'],*[v.ctypes.data for v in (out,a,length,weight,barrier,eye)])
    if not np.isfinite(out).all():raise FloatingPointError('surface')
    return gaussian_filter1d(out-u,c['filter'],axis=0,mode='nearest')[:,inv]

def lattice(x,spacing):
    """Sparse cubic B-spline reconstruction preserves the continuous outer shell.
    Adjacent UV islands receive the same displacement at the same rest position."""
    from scipy.sparse import csr_matrix
    u=(x-x.min(0))/spacing
    i0=np.floor(u).astype(int)
    t=u-i0
    weights=np.stack([(1-t)**3,4-6*t*t+3*t**3,1+3*t+3*t*t-3*t**3,t**3],axis=0)/6
    shape=i0.max(0)+4
    rows=np.arange(len(x))
    col=[];val=[]
    for i,j,k in np.ndindex(4,4,4):
        col.append(np.ravel_multi_index((i0+[i,j,k]).T,shape))
        val.append(weights[i,:,0]*weights[j,:,1]*weights[k,:,2])
    F=csr_matrix((np.array(val,dtype='f').ravel(),(np.tile(rows,64),np.array(col).ravel())),shape=(len(x),np.prod(shape)))
    F=F[:,np.ravel(F.sum(0))>0]
    T=F.T.tocsr().multiply(1/np.maximum(np.asarray(F.sum(0)).T,1.e-7)).tocsr()
    def filter(d):
        y=d.transpose(1,0,2).reshape(len(x),-1)
        return (F@(T@y)).reshape(len(x),-1,3).transpose(1,0,2)
    return filter

def flow(x,e,target,c,lib,control):
    project=lattice(x,c['spacing'])
    # Project only the additional movement. Retain independent strand detail
    # from the underlying FK solve. Remove high-frequency wrinkles from PBD.
    offset=project(target-control)
    fit=preserve(x,e,control+offset,c,lib)
    offset+=project(fit-control-offset)
    z=smoothstep((c['anchor']-x[:,2])/34)
    pin=np.linalg.norm((x-c['pin'])/c['pin_radius'],axis=1)
    z*=smoothstep((pin-.55)/1.8)
    return control+offset*z.astype('f')[None,:,None]

def temples(x,y,c):
    """Slide side locks around cheekbones. Deflect bangs forward, never drag
    the entire fringe back to neutral because a temple entered the eye box."""
    z=np.empty(y.shape[:2],dtype='f')
    sx,sy,sz=c['guard']
    side=smoothstep((abs(x[:,0])-37)/28)*smoothstep((x[:,1]+86)/43)
    loc=smoothstep((-x[:,1]+8)/35)*smoothstep((x[:,2]-1502)/45)*smoothstep((1670-x[:,2])/45)
    for i in range(0,len(y),24):
        sl=slice(i,i+24)
        X,Y,Z=(y[sl]+x).transpose(2,0,1)
        # Two smooth one-sided supports at the outer orbit. Activation is
        # continuous in pose and in rest space, even over duplicate seam IDs.
        pos=np.exp(-.5*((Z-sz)/25)**2)
        temp=side*pos*np.exp(-.5*((Y+58)/30)**2)
        dx=loc*temp*4*np.logaddexp(0,(sx-abs(X))/4)
        dy=loc*(1-side)*pos*np.exp(-.5*((abs(X)-32)/25)**2)*4*np.logaddexp(0,(Y+sy)/4)
        z[sl]=np.hypot(dx,dy)
        y[sl,:,0]+=dx*np.sign(x[:,0])
        y[sl,:,1]-=dy
    return y,z
