"""Carrier-space corrective fields. Lengths in metres, time in seconds."""
import numpy as np
from scipy.spatial import ConvexHull
from scipy.ndimage import gaussian_filter1d

def smooth(t):
    u=np.clip(t,0,1)
    return u*u*(3-2*u)

def response(inp,fps,hz,damping):
    """Causal spring tracking the old motion. Implicit Euler with eight substeps."""
    dt=1/(8*fps); k=2*np.pi*hz
    y=inp[0].copy();v=y*0;out=[]
    for a,b in zip(np.vstack((inp[0],inp[:-1])),inp):
        for j in range(1,9):
            v=(v+dt*k*k*(a+(b-a)*(j/8)-y))/(1+2*damping*k*dt+(k*dt)**2)
            y=y+v*dt
        out.append(y)
    return np.asarray(out)

def shell(p):
    hull=ConvexHull(p);t=hull.simplices.copy()
    a,b,c=p[t].transpose(1,0,2)
    flip=(np.cross(b-a,c-a)*hull.equations[:,:3]).sum(1)<0
    t[flip]=t[flip,::-1]
    return t

def volume(p,t):
    a,b,c=np.moveaxis(p[...,t,:],-2,0)
    return (a*np.cross(b,c)).sum((-2,-1))/6

def project(p,field,mask,strength):
    """Remove first-order net volume flux per half using the same carrier envelope."""
    for side in [1,-1]:
        sel=p[:,0]*side>0
        x=p[sel];x=x-x.mean(0);t=shell(x)
        radial=x*mask[sel,None]*smooth(abs(p[sel,0])/.018)[:,None]
        def flux(q):
            return volume(x+.0001*q,t)-volume(x-.0001*q,t)
        field[sel]-=radial*(strength*flux(field[sel])/flux(radial))
    return field

def modes(p,skin,profile,boundary):
    opt=profile['soft_tissue']
    near,far=profile['depth_m'];cx,cy,cz=profile['half_center_m']
    r=profile['half_width_m'];x,y,z=p.T
    d=(-y-near)/(far-near)
    anchor=smooth(d)**opt['attachment_stiffness']
    gate=boundary*anchor*smooth((1.28-np.abs((z-cz)/r))/.56)*smooth((cx+r-abs(x))/(.48*r))
    gate*=np.where(skin,1,opt['garment_follow'])
    outer=d>.64
    # Zero mean at the outer shell. The centre of motion stays on the old track.
    def center(q):
        return gate*(q-np.average(q[outer],weights=gate[outer]))
    shear=center(d)*opt['deformation_distribution']
    basis=[shear[:,None]*e for e in np.eye(3)]
    # Trace-free extension and a travelling shear across the vertical contour.
    u=(x-cx*np.tanh(x/(.58*r)))/r;v=(y-cy)/r;h=(z-cz)/r
    basis.append(np.stack([center(-.5*u),center(-.5*v),center(h)],1))
    basis.append(np.stack([center(h),center(u*.25),center(-u*.32)],1))
    basis.append(np.stack([0*x,center(h),center(-v*.33)],1))
    return np.array([project(p,a,gate,opt['volume_preservation']) for a in basis]),outer

def drive(signal,profile,kind,proximity):
    cfg=profile['soft_tissue']
    raw=gaussian_filter1d(signal,.62,axis=0)
    lag=response(raw,profile['fps'],cfg['shape_recovery'],cfg['damping'])-raw
    # Balanced redistribution and damped differential strain, no DC resizing key.
    gain=cfg['softness']*float(cfg['enabled'])
    co=np.zeros((len(raw),6))
    co[:,:3]=-.68*raw
    if kind!='B':
        co[:,:3]+=lag*cfg['inertia']*.60
        co[:,3]=(.31*lag[:,2]+.20*lag[:,1])*cfg['elasticity']
        co[:,4]=.36*lag[:,0]*cfg['inertia']
        co[:,5]=(.16*lag[:,2]-.12*raw[:,1])*cfg['elasticity']
    if kind=='D':
        speed=np.linalg.norm(np.gradient(raw,axis=0),axis=1)
        limit=1/(1+(speed/.026)**2)
        limit*=1-cfg['collision_strength']*proximity
        # Progressively stiffen during extreme extension without clipping the waveform.
        load=np.linalg.norm(co,axis=1)*gain
        limit*=1.12/(1+(load/.016)**4)**.25
        co*=gaussian_filter1d(limit,1.1)[:,None]
    return gain*co

def skin_delta(delta,ids,weights,pose,rest):
    # Linear blend skinning of displacement only. Translation cancels.
    v,b,w=weights.T;v=v.astype(int);b=b.astype(int)
    inv=np.full(len(rest)+v.max()+1,-1);inv[ids]=np.arange(len(ids))
    out=np.zeros_like(delta)
    den=np.bincount(v,weights=w)
    for j in np.unique(b[inv[v]>=0]):
        use=(b==j)&(inv[v]>=0)
        ix=inv[v[use]]
        rot=pose[:,j,:3,:3]@rest[j,:3,:3].T
        out[:,ix]+=delta[:,ix]@rot.transpose(0,2,1)*(w[use]/den[v[use]])[None,:,None]
    return out

RANGES = {
    'softness': (0, 1), 'elasticity': (0, 1), 'inertia': (0, 1),
    'damping': (.5, 1.5), 'deformation_distribution': (0, 1.3),
    'volume_preservation': (0, 1), 'attachment_stiffness': (.5, 2),
    'collision_strength': (0, 1), 'garment_follow': (0, 1),
    'shape_recovery': (2, 8),
}

def validate(cfg):
    if type(cfg['enabled']) is not bool:
        raise ValueError('enabled must be boolean')
    for name, (lo, hi) in RANGES.items():
        value = cfg[name]
        if type(value) not in (int, float) or not lo <= value <= hi:
            raise ValueError(f'Calibrate {name} within [{lo}, {hi}] before baking')
