"""Mass-projected forcing for the distributed XPBD solver, with no baked gain."""
from pathlib import Path
import json
import numpy as np
from character import setup,TAIL
from full import configure,settings,law,simulate
from engine import parameters

CFG=json.loads(Path(__file__).with_name('profiles.json').read_text())


def profile(p,key,overrides=None,levels=None):
    if key not in ('C4','C5','C6'):
        raise ValueError('unknown hierarchical preset')
    t=CFG[key].copy()
    if set(overrides or {})-t.keys():
        raise ValueError('unknown calibration field')
    t.update(overrides or {})
    if not 0<=t['common']<=1 or not all(np.isfinite(v) and v>0 for k,v in t.items()
                                         if k not in ('common','hierarchy')):
        raise ValueError('invalid calibration')
    c=settings('C3',{'proximal':t['proximal'],**(levels or {})})
    return dict(configure(p,c),tuning=t)


def regional(groups,p,props,loads,twist):
    law(groups,p,props,loads,twist)
    t=p['tuning']
    for i,g in enumerate(groups):
        if not loads[i,-1]:
            continue
        rear=g['role'] in TAIL
        v=props[i]
        if rear:
            v[:,0]/=t['mass']
            v[:,1]*=t['rear_rate']/np.sqrt(t['mass'])
            v[:,2]*=t['damping']/np.sqrt(t['mass'])
            v[:,5]*=t['tie']
            loads[i]*=t['rear_load']
        elif g['role'] in CFG['families']['front']:
            loads[i]*=t['front_load'] if g['role']!='fringe' else 1
        v[:,3]*=t['bend']
        twist[i]*=t['torque']


def modes(force,weights,shape):
    """Nested mass-orthogonal modes. Global + group + local = original load."""
    w=weights*shape
    den=(w*shape).sum(1)
    if np.any(den<=0):
        raise ValueError('zero modal mass')
    sums=np.einsum('gs,fgsk->fgk',w,force)
    individual=sums/den[None,:,None]
    shared=sums.sum(1,keepdims=True)/den.sum()
    basis=shape[None,:,:,None]
    global_mode=shared[:,:,None]*basis
    per_lock=individual[:,:,None]*basis
    return global_mode,per_lock-global_mode,force-per_lock


def tune(a,hz,rate,damping,target,zeta):
    # Integrate modal acceleration once. Map modal spring/dashpot reactions
    # to the residual load seen by the native distributed springs.
    dt=1/hz
    k=target**2
    c=2*target*zeta
    correction=np.zeros_like(a)
    x=np.zeros_like(a[0])
    v=x.copy()
    for f in range(len(a)):
        v=(v+dt*(a[f]-k*x))/(1+dt*c+dt*dt*k)
        x=x+dt*v
        correction[f]=(rate**2-k)*x+(damping-c)*v
    return a+correction


def hierarchical(groups,p,props,force,hz):
    t=p['tuning']
    result=force.copy()
    for family,roles in CFG['families'].items():
        ids=[i for i,g in enumerate(groups) if g['role'] in roles and props[i,-1,0]>0]
        if not ids:
            continue
        v=props[ids]
        weights=np.divide(1,v[:,:,0],out=np.zeros_like(v[:,:,0]),where=v[:,:,0]>0)
        lengths=np.array([groups[i]['length'] for i in ids])
        s=np.linspace(0,1,v.shape[1])
        shape=lengths[:,None]*s
        global_mode,group,local=modes(force[:,ids],weights,shape)
        w=weights*shape**2
        w/=w.sum(1,keepdims=True)
        rate=np.sqrt((w*v[:,:,1]**2).sum(1))[:,None,None]
        damping=(w*v[:,:,2]).sum(1)[:,None,None]
        if family=='rear':
            shared=2*np.pi*t['swing_hz']
            zeta=t['swing_zeta']
            split=2*np.pi*t['group_hz']*(lengths.mean()/lengths[:,None,None])**.35
        else:
            shared=np.mean(rate)*(.91 if family=='front' else .98)
            zeta=.34
            split=rate*1.05
        mass=t['common']
        # Replace only the selected modal fraction. Leave the local residual
        # to the distributed rod. No second head-acceleration input.
        common=tune(global_mode,hz,rate,damping,shared,zeta)
        separate=tune(group,hz,rate,damping,split,.36)
        result[:,ids]=(1-mass)*force[:,ids]+mass*(common+separate+local)
    return result


def solve(root,g,p,hz,tracks):
    return simulate(g,p,*tracks,hz,True,root/'rod.so',profile_law=regional,
                    force_law=hierarchical if p['tuning']['hierarchy'] else None)
