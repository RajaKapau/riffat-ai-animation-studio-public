"""Additive damped tissue modes for a local carrier. SI units, Z up, -Y forward."""
import numpy as np
from scipy.ndimage import gaussian_filter1d, minimum_filter1d
from soft import smooth, response, volume, shell, project


def fields(p,boundary,depth,center,radius):
    x,y,z=p.T
    cx,cy,cz=center
    d=(-y-depth[0])/(depth[1]-depth[0])
    u=(x-cx*np.tanh(x/(.57*radius)))/radius
    v=(y-cy)/radius
    h=(z-cz)/radius
    gate=boundary*smooth(d)*smooth((1.43-abs(h))/.67)*smooth((cx+radius-abs(x))/(.55*radius))
    zero=x*0
    def mode(a,b,c):
        return project(p,gate[:,None]*np.column_stack((a,b,c)),gate,1.)
    # Depth shear plus reciprocal compression, twist, and distributed bending.
    a=d-.25
    modes=[mode(a,zero,zero),mode(zero,a,zero),mode(zero,zero,a),
           mode(-.5*u,-.5*v,h),mode(h,.25*u,-.37*u),
           mode(.12*u,h,-.53*v),mode(u,-v,zero)]
    # Independent smooth compensators for left and right control volumes.
    for sign in (1,-1):
        radial=p-np.array([sign*cx,cy,cz])
        modes.append(radial*gate[:,None]*smooth(sign*x/.028)[:,None]/radius)
    return np.array(modes)


def excite(signal,carrier,fps,proximity,hz,damping,gain):
    raw=gaussian_filter1d(signal,.72,axis=0)
    lag=response(raw,fps,hz,damping)-raw
    a=np.gradient(np.gradient(gaussian_filter1d(carrier[:,:3,3],1.25,axis=0),axis=0),axis=0)*fps**2
    acceleration=np.einsum('ni,nij->nj',a,carrier[:,:3,:3])
    force=-response(acceleration,fps,hz,damping)/(2*np.pi*hz)**2
    drive=lag+.36*force
    x,y,z=drive.T
    # No DC forcing from the neutral pose. Strain follows differential lag.
    co=np.stack([.66*x,.52*y,.44*z,.57*z+.22*y,.63*x,
                 -.7*z+.32*y,.32*y-.24*z,0*z,0*z],axis=1)*gain
    load=np.linalg.norm(co,axis=1)
    limit=(1+(load/.012)**4)**(-.25)
    limit*=1-.7*gaussian_filter1d(proximity,1)
    return co*limit[:,None]


def constrain(x,fields,co,skin,ids,reference,edges,cap=.17):
    """Project signed volume with two Newton steps then reduce high strain locally in time."""
    p=x.mean(0)
    halves=[]
    for sign in [1,-1]:
        mask=sign*p[:,0]>0
        t=shell(p[mask])
        halves.append((mask,t,volume(x[:,mask],t)))
    radial=[skin(np.broadcast_to(b,x.shape)) for b in fields[-2:]]
    def solve(c):
        y=skin((c@fields.reshape(len(fields),-1)).reshape(x.shape))
        for k,(sel,t,target) in enumerate(halves):
            f=radial[k]
            for _ in range(2):
                q=(x+y)[:,sel]
                vol=volume(q,t)
                rate=(volume(q+.0001*f[:,sel],t)-vol)/.0001
                update=(target-vol)/rate
                c[:,k-2]+=update
                y+=update[:,None,None]*f
        return y
    i,j=edges.T
    lengths=lambda v:np.linalg.norm(v[:,i]-v[:,j],axis=2)
    before=lengths(reference)
    valid=before.min(0)>.001
    for _ in range(5):
        co[:,-2:]=0
        y=solve(co)
        after=reference.copy()
        after[:,ids]+=y
        peak=abs(lengths(after)[:,valid]/before[:,valid]-1).max(1)
        if peak.max()<=cap:break
        scale=np.minimum(1,.96*cap/np.maximum(peak,1e-7))
        co*=gaussian_filter1d(minimum_filter1d(scale,3),.9)[:,None]
    assert peak.max()<=cap and np.isfinite(y).all()
    return co,y
