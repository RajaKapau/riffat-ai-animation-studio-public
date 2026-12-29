"""Independent deformable guides, evaluated entirely in the carrier's rest space.
Lengths in mm, forces in m/s². No oscillator plays without parent motion."""
import numpy as np
from scipy.ndimage import gaussian_filter1d as blur
from dynamics import motion_field,spring,lagged
from hair import smoothstep

def unit(x):
    return x/np.maximum(1e-8,np.linalg.norm(x,axis=-1,keepdims=True))
def soft(x,s):
    return s*np.tanh(x/s)

def sectors(x,c):
    origin=np.array(c['scalp'])
    a=x-origin
    phi=np.arctan2(a[:,0],-a[:,1])
    front=smoothstep((np.cos(phi)-.28)/.53)
    t=np.clip((c['anchor']-x[:,2])/(c['anchor']-c['rear_end']-(c['fringe_end']-c['rear_end'])*front),0,1.05)
    # A compact pinned patch at the barrette and a zero-slope support near roots.
    pin=np.linalg.norm((x-c['pin'])/c['pin_radius'],axis=1)
    freedom=smoothstep((pin-.62)/1.45)*smoothstep(t/.37)
    return phi,front,t,freedom

def propagate(load,hz,damping,lag,k,kind,fps):
    # Guide samples use a common spatial basis. In the cascade each stage
    # receives the acceleration and partly inherits its parent's displacement.
    f,m,d=load.shape
    stages=[]
    root=None
    for i in range(k):
        s=(i+1)/k
        w=hz*(1.16-.29*s)
        if kind=='spring':
            z=load if root is None else root
            if root is None:root=spring(load,hz,damping,fps,8)
            y=root
        elif kind=='chain':
            z=load if not stages else .54*load+.46*stages[-1]
            y=spring(z,w,damping,fps,8)
        else:
            # Damped position-Verlet with a compliant attachment to previous
            # levels. State represents lateral deflection, not bone length.
            dt=1/(fps*10)
            omega=(2*np.pi*w[:,None])
            drag=np.exp(-2*damping[:,None]*omega*dt)
            x=np.zeros((m,d));prev=x.copy();ans=[]
            target=load if not stages else .66*load+.34*stages[-1]
            for j in range(f):
                for sub in range(10):
                    z=target[max(0,j-1)]+(target[j]-target[max(0,j-1)])*((sub+1)/10.)
                    nxt=x+(x-prev)*drag+(omega*dt)**2*(z-x)
                    prev,x=x,nxt
                ans.append(x)
            y=np.stack(ans)
        stages.append(y)
    return np.stack([lagged(r,np.full(m,i*lag))for i,r in enumerate(stages)],2)

def guide_motion(H,c,preset):
    k,n,fps=c['levels'],c['guides'],c['fps']
    phi=np.arange(n)*2*np.pi/n
    radial=np.stack([np.sin(phi),-np.cos(phi),np.zeros(n)],1)
    tangent=np.stack([np.cos(phi),np.sin(phi),np.zeros(n)],1)
    front=smoothstep((np.cos(phi)-.28)/.53)
    center=np.array(c['scalp'])*.001
    pts=center+.105*radial
    pts[:,2]=(.001*c['rear_end']+.001*(c['fringe_end']-c['rear_end'])*front)
    a,gate=motion_field(H,pts,center,fps,.45,1.14)
    # Remove the static bias of a sustained head tilt. Preserve the impact
    # upon both acceleration and reversal.
    a=a-.84*blur(a,6.7,axis=0,mode='nearest')
    delta=a-blur(a,2.35,axis=0,mode='nearest')
    a=soft(a+preset['kick']*delta,5.)
    side=(a*tangent).sum(-1)
    out=(a*radial).sum(-1)
    rise=a[:,:,2]
    inputs=np.stack([side,out,rise],2)
    hz=preset['hz']*(1+.21*front+.066*np.sin(3*phi)+.043*np.cos(5*phi))
    damp=preset['damp']*(1+.05*np.cos(3*phi))
    if preset['mode'] not in ('chain','spring','hybrid'):
        raise ValueError('unknown guide integrator')
    # Optional per-sector artistic control. All ones reproduce the tested sweep.
    gains=np.asarray(c.get('sector_gains',np.ones(n)),dtype=float)
    if gains.shape!=(n,) or not np.isfinite(gains).all() or (gains<0).any():
        raise ValueError('invalid sector gains')
    inputs*=gains[None,:,None]
    data=propagate(inputs,hz,damp,preset['lag'],k,preset['mode'],fps)
    if preset['echo']:
        # Art-directed leading arc and slower release. Differences of two
        # causal filtered responses vanish after settling.
        slow=spring(inputs,hz*.73,damp+.12,fps,8)
        fast=spring(inputs,hz*1.38,damp+.05,fps,8)
        data+=preset['echo']*(fast-slow)[:,:,None,:]*np.linspace(.36,1.15,k)[None,None,:,None]
    # Ease the high angular speed transients only.
    data*= (.21+.79*gate)[:,None,None,None]
    return data

def interpolate(table,phi,t):
    _,n,k,_=table.shape
    u=phi*n/(2*np.pi)
    j=np.floor(u).astype(int)
    v=np.clip(t*k-.5,0,k-1.001)
    i=v.astype(int)
    frac=(u-j).astype('f')[:,None]
    s=(v-i).astype('f')[:,None]
    table=table.astype('f')
    return ((1-frac)*((1-s)*table[:,j%n,i]+s*table[:,j%n,i+1])
            +frac*((1-s)*table[:,(j+1)%n,i]+s*table[:,(j+1)%n,i+1]))

def reconstruct(x,H,c,tag,control):
    p=c['presets'][tag]
    table=guide_motion(H,c,p)
    phi,front,t,freedom=sectors(x,c)
    side=np.abs(np.sin(phi))
    rad=np.stack([np.sin(phi),-np.cos(phi),np.zeros(len(x))],1).astype('f')
    tan=np.stack([np.cos(phi),np.sin(phi),np.zeros(len(x))],1).astype('f')
    # A layered deflection profile. Distal response is less uniform on the
    # exposed shell. The original bone solve remains below the new surface.
    shell=smoothstep((np.linalg.norm(x[:,:2]-np.array(c['scalp'][:2]),axis=1)-63)/48)
    w=(freedom*(.32+.68*t**p['bend'])*(.79+.21*shell)).astype('f')
    result=np.empty_like(control)
    correction=np.empty(control.shape[:2],dtype='f')
    for f in range(0,len(H),36):
        sl=slice(f,f+36)
        a,b,d=interpolate(table[sl],phi,t).transpose(2,0,1)
        scale=p['gain']
        da=w*soft(12*scale*a,p['cap'])*(1-.23*front)
        db=w*soft(10*scale*b,p['cap']*.81)
        # Suppress inward motion near the face; redirect sideways into an arc.
        dr=np.maximum(db,0)+np.minimum(db,0)*(.24-.21*front)
        dr+=abs(da)*(.10+.055*side)
        dh=w*soft(6.1*scale*d,p['cap']*.43)*(.35+.65*side)
        dh+=(abs(da)*.21+abs(db)*.34)*p['lift']
        prior=control[sl]
        active=prior+tan*da[:,:,None]+rad*dr[:,:,None]
        active[:,:,2]+=dh
        # Smooth elliptical face proxy. Constrain only the portion of each
        # strand that reaches the eye or cheek shell.
        X,Y,Z=(active+x).transpose(2,0,1)
        ax,ay,az=c["eye"]
        ellipse=((np.sqrt(X*X+9)-31)/ax)**2+((Z-1599)/az)**2
        frontwall=-ay+14*np.minimum(ellipse,2.5)
        gate=smoothstep((-x[:,1]-45)/28)*smoothstep((2.5-ellipse)/1.3)
        push=gate*np.logaddexp(0.,(Y-frontwall)/2.3)*2.3
        active[:,:,1]-=push
        correction[sl]=push
        result[sl]=active
    return result,table,correction
