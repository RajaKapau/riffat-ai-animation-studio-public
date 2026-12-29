"""Deterministic, offline damped secondary response. Independent of bpy and character names."""
import re
import numpy as np
from scipy.ndimage import gaussian_filter1d as smooth
from scipy.spatial.transform import Rotation as Rot

def unit(x):
    return x/np.maximum(np.linalg.norm(x,axis=-1,keepdims=True),1.e-12)

def spring(load,params,fps,steps=8):
    """Implicit velocity update for a spring about the authored equilibrium."""
    m=params['mass']
    k=params.get('stiffness',m*(2*np.pi*params['hz'])**2)
    c=2*params['damping']*np.sqrt(m*k)
    dt=1/(fps*steps)
    x=np.zeros(load.shape[1:])
    v=x.copy()
    back=1/(m+c*dt+k*dt**2)
    gain=np.asarray(params['gain'])
    result=[]
    last=load[0]
    for a in load:
        for i in range(steps):
            u=last+(a-last)*((i+1)/steps)
            v=(m*v+dt*(m*gain*u-k*x))*back
            x=x+dt*v
        result.append(x)
        last=a
    cap=np.asarray(params['limit'])
    return cap*np.tanh(np.asarray(result)/cap)

def excitation(mat,point,c,fps):
    q=(mat@np.r_[point,1])[:,:3]
    filtered=smooth(q,.030*fps,axis=0,mode='nearest')
    a=np.gradient(np.gradient(filtered,axis=0),axis=0)*fps**2
    g=np.array([0.,0.,-9.81])
    # Only the changing component of gravity. The rest silhouette already incorporates sag.
    local=np.einsum('nji,nj->ni',mat[:,:3,:3],g*c['gravity']-a)-g*c['gravity']
    return c['force']*np.tanh(local/c['force'])

def delay(rows,frames):
    t=np.arange(len(rows))
    return np.column_stack([np.interp(t-frames,t,x) for x in rows.T])

def level(signal,value,limits):
    if not 1<=value<=10:raise ValueError('Bounce must lie in [1,10]')
    u=np.array(signal)*[np.sqrt(value-1),np.sqrt(value-1),value-1]
    over=np.maximum(0,np.abs(u)-1)
    return np.sign(u)*(np.minimum(1,np.abs(u))+over/(1+(over/(np.array(limits)-1))**4)**.25)

def bounded_response(reference,proposed,blend,limits,intensity=4):
    """Upper-bound physical amplitude independently of the calibrated level control."""
    def stats(x):
        out=level(x,intensity,limits)
        return np.stack([np.max(abs(out),axis=0),np.sqrt(np.mean(out*out,axis=0))])
    target=stats(reference)
    u=(1-blend)*reference+blend*proposed
    u-=np.mean(u-reference,axis=0)
    low=np.zeros(3);high=np.ones(3)*1.12
    for i in range(25):
        mid=(low+high)/2
        ok=np.all(stats(u*mid)<=target,0)
        low=np.where(ok,mid,low);high=np.where(ok,high,mid)
    return u*low

def simulate(data,poses,cfg,fps,preset):
    w=dict(zip(cfg['parameters'],cfg['presets'][preset],strict=True))
    names=data['names'].tolist()
    rest=data['rest']
    def mount(c):
        j=names.index(cfg['roles'][c['anchor']])
        return poses['root']@poses['world'][:,j]@np.linalg.inv(rest[j])
    base=poses['ref']
    c=cfg['bounce']
    drive=excitation(mount(c),c['point'],c,fps)
    move=spring(drive,c,fps,c['substeps'])/c['limit']
    bounce=bounded_response(base,move,w['bounce_mix'],c['ceilings'],cfg['baseline']['Bounce']) if w['bounce_mix'] else base
    rotations={}
    for label,c in cfg['families'].items():
        carrier=mount(c)
        for j,name in enumerate(names):
            match=re.match(c['pattern'],name)
            if not match:continue
            q=poses['rot'][:,j]
            if not w[label]:
                rotations[name]=q
                continue
            order=int(match.group(1))
            mat=rest[j,:3,:3].astype(float)
            point=np.array(c['point'])*.36+rest[j,:3,3]*.64
            force=excitation(carrier,point,c,fps)
            lever=mat[:,1]
            torque=np.cross(lever,force)
            tilt=spring(torque,c,fps)
            tilt=delay(tilt,c['lag']*(order-1)*fps/30)
            addition=tilt@mat
            gain=c.get('protected_gain',1.) if re.search(c.get('protected','(?!)'),name) else 1.
            old=Rot.from_quat(q[:,[1,2,3,0]])
            keep=1-w[label]*(1-c['retain'])*gain
            modified=Rot.from_rotvec(old.as_rotvec()*keep)*Rot.from_rotvec(addition*(gain*w[label]))
            rows=modified.as_quat()[:,[3,0,1,2]]
            rows[1:]*=np.cumprod(np.where(np.sum(rows[1:]*rows[:-1],axis=1)<0,-1.,1.))[:,None]
            rotations[name]=rows
    return rotations,bounce,w
