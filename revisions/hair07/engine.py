"""Head-space XPBD guide dynamics. All geometry in metres, times in seconds."""
import ctypes as ct
import json
from pathlib import Path
import sys

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation

from drive import apply

HERE=Path(__file__).resolve().parent
REG=json.loads((HERE/'registry.json').read_text())
sys.path.insert(0,str(HERE.parent/'phy06'))
from skin06 import pre_skin


def controls(settings=None):
    source=dict(settings or {})
    if 'reference' in source:
        if source['reference']!='compliant_cards_v1':
            raise ValueError('unknown legacy profile')
        source={'intensity':source['selected_level']}
    out={k:5 for k in REG['controls']}
    if source.keys()-out.keys():
        raise ValueError('unknown control')
    out.update(source)
    if any(type(v) is not int or not 1<=v<=10 for v in out.values()):
        raise ValueError('choose integer levels 1..10')
    return out


def unit(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-10)


def groom_paths(groom,stations):
    """HAIR-01 offsets and guide flags. No followers or geometry exported."""
    if groom is None:
        return []
    points=groom['points']
    offsets=groom['offsets']
    if (len(offsets)!=len(groom['guides'])+1 or offsets[0] or offsets[-1]!=len(points)
            or np.any(np.diff(offsets)<=0) or not np.isfinite(points).all()):
        raise ValueError('invalid guide buffer')
    paths=[]
    for i in np.flatnonzero(groom['guides']):
        a=points[offsets[i]:offsets[i+1]]
        length=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
        if length[-1]>1.e-4:
            paths.append(np.stack([np.interp(stations*length[-1],length,x) for x in a.T],axis=1))
    return np.asarray(paths)


def build(x,labels,coord,p,groom=None,n=9):
    """A clump is a mapped set of vertices, not necessarily a single UV island."""
    if (len(x)!=len(labels) or coord.shape!=labels.shape or np.any((coord<0)|(coord>1))
            or not np.isfinite(coord).all() or not np.isfinite(x).all() or n<4):
        raise ValueError('invalid rest data')
    if x.shape!=(len(x),3) or labels.ndim!=1 or not len(x):
        raise ValueError('expected XYZ clump vertices')
    if p['regions'].keys()-REG['profiles'].keys() or p.get('overrides',{}).keys()-p['regions'].keys():
        raise ValueError('unknown region or override')
    names=[(i,k) for k,indices in p['regions'].items() for i in indices]
    if sorted(i for i,k in names)!=np.unique(labels).tolist():
        raise ValueError('missing or duplicate clump')
    t=np.linspace(0,1,n)
    paths=groom_paths(groom,t)
    groups=[]
    for label,kind in sorted(names):
        use=np.flatnonzero(labels==label)
        y=x[use]
        u=coord[use]
        weights=np.exp(-.5*((t[:,None]-u)/.084)**2)
        curve=(weights@y)/weights.sum(1,keepdims=True)
        external=False
        if len(paths) and kind not in ('scalp','braid'):
            err=np.linalg.norm(paths-curve,axis=2).mean(1)
            other=paths[err.argmin()]
            if err.min()<.032:
                # Blend curvature only, keeping both mapped endpoints exact.
                dif=other-curve
                curve+=.18*(dif-(1-t[:,None])*dif[0]-t[:,None]*dif[-1])
                external=True
        lengths=np.linalg.norm(np.diff(curve,axis=0),axis=-1)
        if min(lengths)<1e-6:
            raise ValueError('ambiguous longitudinal coordinate')
        offset=y-CubicSpline(t,curve)(u)
        groups.append(dict(label=int(label),kind=kind,ids=use,bind=curve,u=u,offset=offset,
                           width=np.percentile(np.linalg.norm(offset,axis=1),65),
                           length=sum(lengths),external=external))
    return groups


def parameters(groups,p,advanced):
    n=len(groups[0]['bind'])
    s=np.linspace(0,1,n)
    props=np.zeros((len(groups),n,9))
    loads=np.zeros_like(props[:,:,0])
    twists=loads.copy()
    for i,g in enumerate(groups):
        kind=g['kind']
        c=controls({**controls(p.get('controls')),**p.get('overrides',{}).get(kind,{})})
        hz,zeta,drive,density,radius,reference=REG['profiles'][kind]
        aspect=np.clip(g['length']/reference,.48,2.3)
        thickness=np.clip(g['width']/(radius*3),.55,2)
        mass=density*g['length']*thickness**.4/n
        # Material taper and load act before projection, never scale the baked result.
        inertia=2**((c['inertia']-5)/7)
        flexibility=2**((c['flexibility']-5)/8)
        spread=(c['independence']-1)/9
        internal=(c['internal']-1)/9 if advanced else 0.
        rate=2*np.pi*hz*aspect**(-.18-.21*spread)*thickness**.065/np.sqrt(inertia*flexibility)
        omega=rate*(1.65-.72*s)
        props[i,:,0]=1/(mass*inertia*(1.2-.62*s))
        props[i,0,0]=0
        props[i,:,1]=omega
        props[i,:,2]=2*omega*zeta*2**((5-c['persistence'])/5)
        props[i,:,3]=rate*6/(1+internal*1.8*s)
        props[i,:,6]=radius*thickness**.3*(1.1-.45*s)
        props[i,:,7]=max(3000,2e7*mass)
        props[i,:,8]=np.clip(g['length']*7,.35,3.)
        loads[i]=drive*(.35+.10*c['intensity'])*s**1.28
        twists[i]=internal*s**1.6
        if not drive:
            props[i,:,0]=0
            twists[i]=0
        if advanced and drive:
            if kind in ('secondary','wisp') and g['length']>.22:
                parents=[j for j,r in enumerate(groups) if r['kind']=='tail']
            else:
                parents=[j for j,r in enumerate(groups[:i]) if r['kind']==kind]
            if parents:
                j=min(parents,key=lambda k:np.linalg.norm(groups[k]['bind']-g['bind']))
                props[i,:,4]=j*n+np.arange(n)
                props[i,:,5]=rate*(2.3-2.1*spread)*(1.3-.8*s)
    return props,loads,twists


def capsules(p,H,D):
    objects=p.get('capsules',[])
    table=np.empty((len(H),len(objects),7))
    rel=np.linalg.inv(H)@D
    for i,(name,carrier,a,b,radius) in enumerate(objects):
        if radius<=0 or carrier not in ('head','body'):
            raise ValueError(name)
        ends=np.array([a,b])
        table[:,i,:6]=(apply(rel,ends).reshape(-1,6) if carrier=='body' else ends.ravel())
        table[:,i,6]=radius
    return table


def inputs(rest,H,hz):
    """Finite differences of world-space bind points include tangential and centripetal load."""
    z=apply(H,rest.reshape(-1,3))
    acc=np.diff(z,axis=0,n=2)*hz**2
    acc=np.pad(acc,((1,1),(0,0),(0,0)))
    gravity=np.array([0.,0.,-9.81])
    # Bind already includes static sag, integrate only changes in gravitational loading.
    return ((gravity-acc)@H[:,:3,:3]-gravity@H[0,:3,:3]).reshape(len(H),*rest.shape)


def simulate(groups,p,H,D,hz,advanced,library,*,profile_law=None,force_law=None):
    if hz not in (60,120) or len(H)<3 or H.shape!=D.shape or H.shape[1:]!=(4,4):
        raise ValueError('invalid carrier clock or matrices')
    r=np.ascontiguousarray([g['bind'] for g in groups],dtype=np.float64)
    if r.ndim!=3 or r.shape[-1]!=3 or r.shape[1]<4:
        raise ValueError('expected equal length XYZ guides')
    props,load,twist=parameters(groups,p,advanced)
    if profile_law is not None:
        # Parameter hook only. Preserve native array layout and parent indices.
        profile_law(groups,p,props,load,twist)
        parents=props[:,:,4]
        if np.any((parents<0)|(parents>=r.shape[0]*r.shape[1])):
            raise ValueError("invalid parent station")
    caps=capsules(p,H,D)
    raw=inputs(r,H,hz)
    forces=raw*load[...,None]
    if force_law is not None:
        shaped=force_law(groups,p,props,forces,hz)
        if shaped.shape!=forces.shape or shaped.dtype!=forces.dtype:
            raise ValueError("invalid force profile")
        forces=shaped
    if not all(np.isfinite(a).all() for a in (r,props,forces,caps,H,D)):
        raise ValueError('invalid state')
    q=np.zeros((len(H),4))
    out=np.zeros_like(forces,order='C')
    f=ct.CDLL(str(Path(library).resolve())).advance
    fp=np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
    f.argtypes=[ct.c_int]*5+[ct.c_double]+[fp]*6
    f.restype=None
    f(len(H),*r.shape[:2],caps.shape[1],7,1/hz,r,props,np.ascontiguousarray(forces),caps,out,q)
    if not np.isfinite(out).all():
        raise ValueError('divergent dynamics')
    # Distributed torsional spring. Excitation is the axial component of angular acceleration.
    w=Rotation.from_matrix(H[:-1,:3,:3].transpose(0,2,1)@H[1:,:3,:3]).as_rotvec()*hz
    alpha=np.pad(np.diff(w,axis=0)*hz,((1,1),(0,0)))
    torque=-np.einsum('fi,gni->fgn',alpha,unit(np.gradient(r,axis=1)))*twist*load
    theta=np.zeros_like(torque)
    vel=np.zeros_like(load)
    for i in range(1,len(H)):
        vel=(vel+(torque[i]-props[:,:,1]**2*theta[i-1])/hz)/(
            1+props[:,:,2]/hz+(props[:,:,1]/hz)**2)
        theta[i]=.18*np.tanh((theta[i-1]+vel/hz)/.18)
    return out,theta,q


def transfer(groups,delta,theta,advanced,linear=None):
    """Transport section frames and invert any supplied pre-existing skin rotation once."""
    frames,_,n,_=delta.shape
    result=np.zeros((frames,sum(len(g['ids']) for g in groups),3),'f')
    t=np.linspace(0,1,n)
    for j,g in enumerate(groups):
        u=g['u']
        d=delta[:,j]
        shift=CubicSpline(t,d,axis=1)(u)
        if advanced and d.any():
            ref=unit(np.gradient(g['bind'],axis=0))
            new=unit(np.gradient(g['bind']+d,axis=1))
            rot=np.cross(ref,new)*.68+theta[:,j,:,None]*new
            rot[:,0]=0
            angles=CubicSpline(t,rot,axis=1)(u)
            r=Rotation.from_rotvec(angles.reshape(-1,3))
            offset=np.broadcast_to(g['offset'],angles.shape)
            shift+=r.apply(offset.reshape(-1,3)).reshape(angles.shape)-offset
        # Pin the proximal 5%, ease the transition over the next 15%.
        a=np.clip((u-.05)/.15,0,1)
        result[:,g['ids']]=shift*(a*a*(3-2*a))[:,None]
    return pre_skin(linear,result) if linear is not None else result


def face_guard(groups,delta,p):
    """Unilateral swept cheek guard on the mesh after guide interpolation.

    Preserve the initial radial separation in the horizontal face cylinder.
    Project inward chords onto the tangent plane with a small eye margin.
    """
    guard=p.get('face_guard')
    if not guard:
        return delta
    for g in groups:
        if g['kind'] not in guard['regions']:
            continue
        bind=CubicSpline(np.linspace(0,1,len(g['bind'])),g['bind'])(g['u'])+g['offset']
        normal=unit(bind[:,:2]-guard['axis_xy'])
        v=delta[:,g['ids']].astype(float)
        radial=(normal*v[:,:,:2]).sum(2)
        speed=np.linalg.norm(v,axis=2)
        # Keep the chord in the outer half-space of the rest tangent.
        req=guard['slope']*speed
        repair=np.maximum(0,req-radial)
        v[:,:,:2]+=repair[:,:,None]*normal
        delta[:,g['ids']]=v
    return delta
