"""Vectorized inertial bending for authored FK chains. Units m, s, radians."""
import numpy as np
from scipy.ndimage import gaussian_filter1d as blur, maximum_filter1d
from scipy.spatial.transform import Rotation as Rotation


def unit(x):
    return x/np.maximum(1e-12,np.linalg.norm(x,axis=-1,keepdims=True))


def paths(parents, indices):
    """Segment order follows topology, including forks and reverse-numbered names."""
    active=set(map(int,indices))
    paths={}
    for j in sorted(active):
        route=[]
        k=j
        while k in active:
            if k in route:
                raise ValueError('Hierarchy cycle')
            route.append(k)
            k=int(parents[k])
        paths[j]=route[::-1]
    return paths


def lagged(x,frames):
    a=np.maximum(0,np.arange(len(x))[:,None]-np.asarray(frames))
    low=a.astype(int)
    k=np.arange(x.shape[1])
    return x[low,k]+(a-low)[...,None]*(x[np.minimum(low+1,len(x)-1),k]-x[low,k])


def spring(target,hz,damping,fps,substeps):
    """Implicit velocity with linearly interpolated load. k/m=w², c/m=2*zeta*w."""
    if substeps<1 or fps<=0 or np.min(hz)<=0 or np.min(damping)<=0:
        raise ValueError('Invalid dynamics')
    dt=1/(fps*substeps)
    w=2*np.pi*np.asarray(hz)[:,None]
    den=1+2*np.asarray(damping)[:,None]*w*dt+(w*dt)**2
    x=np.zeros_like(target[0],dtype=float)
    v=x.copy()
    prev=target[0]
    result=[]
    for dst in target:
        for k in range(1,substeps+1):
            load=prev+(dst-prev)*(k/substeps)
            v=(v+dt*w*w*(load-x))/den
            x=x+dt*v
        result.append(x)
        prev=dst
    return np.asarray(result)


def motion_field(mats,points,origin,fps,gravity,angular):
    """Point acceleration includes tangential and centripetal terms from rotation."""
    R=mats[:,:3,:3]
    def accel(x):
        q=blur(x,.029*fps,axis=0,mode='nearest')
        return np.gradient(np.gradient(q,axis=0),axis=0)*fps*fps
    offsets=np.einsum('fij,kj->fki',R,points-origin)
    track=mats[:,:3,3]+R@origin
    a=accel(track)[:,None,:]+angular*accel(offsets)
    g=np.array([0.,0.,-9.81])*gravity
    load=(g-a)@R-g
    turn=np.linalg.norm(np.gradient(R,axis=0),axis=(1,2))*fps/np.sqrt(2)
    # Attenuate only the additional solve at abrupt changes of heading.
    gate=1/(1+(maximum_filter1d(turn,size=5)/7.5)**3)
    return load,blur(gate,1.25)


def limit_vector(x,limit):
    amp=np.linalg.norm(x,axis=-1,keepdims=True)
    return unit(x)*limit*np.tanh(amp/limit)


def response(data,poses,group,preset,ids,carrier,fps,steps):
    rest=data['rest']
    rr=paths(data['parent'],ids)
    levels=np.array([len(rr[j]) for j in ids])
    depth=np.array([max(len(path) for path in rr.values() if j in path) for j in ids])
    s=levels/depth
    anchor=rest[carrier,:3,3]
    basis=rest[ids,:3,:3]
    lever=basis[:,:,1]
    point=rest[ids,:3,3]+lever*data['length'][ids,None]
    world=poses['root']@poses['mats'][:,carrier]@np.linalg.inv(rest[carrier])
    field,gate=motion_field(world,point,anchor,fps,group['gravity'],preset['angular'])
    # Project onto each hinge's tangent plane. The anatomical outward half-space
    # constrains inward bending near face/neck, torso and skirt.
    radial=point-np.array(group.get('center',anchor))
    radial[:,2]=0
    normal=unit(radial)
    freedom=group['normal']
    if 'hinge' in group:
        normal=np.tile(np.asarray(group['hinge']),(len(ids),1))
    normal=unit(normal-lever*(normal*lever).sum(1,keepdims=True))
    normal_drive=np.sum(field*normal,axis=2,keepdims=True)
    tangent=field-normal*normal_drive
    positive=normal_drive.clip(min=0)
    inward=normal_drive.clip(max=0)
    outward=freedom[0]*positive+freedom[1]*inward
    if preset['clearance']:
        # Extra separation during sideways flexion, zero at equilibrium.
        outward+=group.get('clearance',0)*np.linalg.norm(tangent,axis=-1,keepdims=True)
    bend=tangent*group.get('shear',1)+normal*outward
    torque=np.cross(lever,bend)
    phase=(levels-1)*group['lag']*preset['delay']
    # Shorter strands settle faster. Keep nearby strands coupled to one carrier.
    L=np.array([sum(data['length'][k] for k in rr[j]) for j in ids])
    rate=group['hz']*preset['rate']*(1.17-.26*s)*np.clip((np.median(L)/np.maximum(L,.005))**.085,.9,1.1)
    damping=np.full(len(ids),group['damping']*preset['damping'])
    load=limit_vector(torque/group['scale'],1.75)
    raw=spring(load,rate,damping,fps,steps)
    # Proximal bend propagates to children. Solve in a common reference basis
    # before conversion to each bone's own rest frame.
    linked=raw.copy()
    index={j:i for i,j in enumerate(ids)}
    for z in np.argsort(levels):
        j=ids[z]
        if levels[z]>1:
            a=index[data['parent'][j]]
            share=preset['coupling']
            linked[:,z]=(1-share)*raw[:,z]+share*linked[:,a]
    x=lagged(linked,phase)
    cap=np.radians(group['degrees'])*(group.get('root',.24)+(1-group.get('root',.24))*s**1.35)
    cap*=np.where(levels==depth,preset['tip'],1.0)
    if group.get('free_from'):
        cap*=np.clip((levels-group['free_from'])/2,0,1)
    weights=(preset['intensity']*preset.get(group['class'],1)*group.get('intensity',1))
    tilt=limit_vector(x,1.)*cap[None,:,None]*weights
    tilt*=((1-group['pivot'])+group['pivot']*gate)[:,None,None]
    local=np.einsum('fki,kij->fkj',tilt,basis)
    return local,rate,damping,phase,np.degrees(cap*weights)


def compose(q,add):
    old=Rotation.from_quat(q.reshape(-1,4)[:,[1,2,3,0]])
    new=old*Rotation.from_rotvec(add.reshape(-1,3))
    out=new.as_quat()[:,[3,0,1,2]].reshape(q.shape)
    sign=np.where((out[1:]*out[:-1]).sum(-1)<0,-1.,1.)
    out[1:]*=np.cumprod(sign,axis=0)[...,None]
    return out
