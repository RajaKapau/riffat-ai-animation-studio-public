"""Carrier-space inertial residual. Metres, seconds, X lateral, Y posterior, Z vertical."""
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.transform import Rotation
from soft import smooth, response, project

DEFAULTS=dict(size=7,shape=1,vertical_bounce=4,lateral_response=1,
              forward_backward_response=1,angular_inertia=1,elasticity=7,damping=6)


def settings(values):
    data=DEFAULTS.copy()
    names={'Bounce':'vertical_bounce','bust_size':'size','bust_shape':'shape'}
    for key,value in values.items():
        k=names.get(key,key)
        if k not in data or type(value) not in (int,float) or not 1<=value<=10:
            raise ValueError(key)
        data[k]=value
    return data


def f_parameters(c):
    return 3.45, .64*(c['damping']/6)**.5, 1.48*c['elasticity']/7


def acceleration(carrier,origin,centers,fps,boundary='linear'):
    """Rigid point acceleration split into translation and angular contributions.
    d²(R r)/dt² includes angular acceleration and centripetal acceleration.
    """
    R=carrier[:,:3,:3]
    def project_acc(x):
        if boundary=='linear':
            # Continuous takes should not accelerate just because the array starts.
            n=int(np.ceil(4*fps/30))+2
            t=np.arange(1,n+1)[:,None]
            x=np.vstack((x[0]-t[::-1]*(x[1]-x[0]),x,x[-1]+t*(x[-1]-x[-2])))
            x=gaussian_filter1d(x,fps/30,axis=0)[n:-n]
        elif boundary=='hold':
            # Standalone shots may explicitly hold the first and last poses.
            x=gaussian_filter1d(x,fps/30,axis=0,mode='nearest')
        else:
            raise ValueError('Unknown endpoint treatment')
        a=np.gradient(np.gradient(x,axis=0),axis=0)*fps**2
        return -np.einsum('nji,nj->ni',R,a)
    linear=project_acc(R@origin+carrier[:,:3,3])
    angular=np.stack([project_acc(R@(c-origin)) for c in centers],axis=1)
    omega=Rotation.from_matrix(R[:-1].transpose(0,2,1)@R[1:]).as_rotvec()*fps
    return linear,angular,omega


def surfaces(p,boundary,area,near,far,radius):
    """One smooth partition for each half, independent of material seams."""
    x=p[:,0]
    gate=boundary*smooth((-p[:,1]-near)/(far-near))
    halves=[x>0,x<0]
    centers=np.array([np.average(p[m],axis=0,weights=area[m]) for m in halves])
    basis=[]
    for sign in [1,-1]:
        share=smooth(.5+sign*x/radius)
        for e in np.eye(3)[:2]:
            basis.append(project(p,(gate*share)[:,None]*e,gate,1))
    for c,sign in zip(centers,[1,-1]):
        basis.append((p-c)*(gate*smooth(sign*x/(radius*.45)))[:,None]/radius)
    return centers,np.array(basis)


def inertia(linear,angular,observed,radius,vertical_rms,proximity,controls,fps):
    """Replace only part of the measured dynamic center, keeping local shape intact."""
    c=settings(controls)
    xy=np.array([c['lateral_response'],c['forward_backward_response']])
    amount=(xy-1)/9
    angular_share=(c['angular_inertia']-1)/9
    load=linear[:,None,:2]+angular_share*angular[:,:,:2]
    # Set the horizontal travel budget from measured vertical RMS and attachment radius.
    travel=min(np.sqrt(2)*vertical_rms,radius/4)
    # Sideways compliance exceeds depth compliance. Scale frequency as a gravity pendulum.
    hz=np.sqrt(9.81/radius)/(2*np.pi)*np.array([1.,1.22])
    damping=np.array([.62,.72])*np.sqrt(c['damping']/6)
    natural=(2*np.pi*hz)**2
    # Set the force range at twice the upper quintile of ordinary carrier
    # acceleration so rare turn peaks cannot drown out the sway between turns.
    typical=np.percentile(abs(linear[:,:2]),80,axis=0)
    force_limit=np.clip(2*typical,natural*travel/4,natural*travel)
    equilibrium=np.tanh(load/force_limit)*travel
    target=np.stack([response(row,fps,hz,damping) for row in equilibrium.transpose(1,0,2)],1)
    # A stationary input cannot introduce a new sway. Reduce existing center response
    # only while the measured load or its spring response is active.
    activity=smooth(np.linalg.norm(target,axis=2)/(.35*travel))
    # Only remove the in-phase component. The orthogonal inherited motion is
    # not a duplicate response and includes the lift-depth coupling.
    proj=(observed[:,:,:2]*target).sum(2)/(np.square(target).sum(2)+1e-14)
    residual=target*(1-np.clip(proj,0,1)*activity)[:,:,None]
    atten=1-.60*gaussian_filter1d(proximity,1)
    correction=amount*residual*atten[:,None,None]
    return correction,target,dict(hz=hz.tolist(),damping=damping.tolist(),travel_m=float(travel),
                                 load_limits=force_limit.tolist())


def primary_controls(values):
    """Return the legacy rig channels for a primary bake, without editing the rig."""
    c=settings(values)
    return {'bust_size':c['size'],'bust_shape':c['shape'],'Bounce':c['vertical_bounce']}


def fit_response(f, basis, transform, linear, angular, measured, radius, rz, proximity,
                 controls, fps, skin, ind, reference, edges):
    """Fit a center change on top of measured shape, without adding another vertical oscillator."""
    from elastic import constrain
    c=settings(controls)
    correction,target,params=inertia(linear,angular,measured,radius,rz,proximity,c,fps)
    co=np.zeros((len(f),len(basis)))
    co[:,:4]=np.linalg.solve(transform,correction.reshape(len(f),4).T).T
    amount=(max(c['lateral_response'],c['forward_backward_response'])-1)/9
    if not amount:
        return co,np.zeros_like(f),target,params
    co,y=constrain(f,basis,co,skin,ind,reference,edges,cap=.17*amount)
    return co,y,target,params
