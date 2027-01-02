"""Versioned full-length profile on the HAIR-07 native solver."""
from pathlib import Path
import sys,json,time,resource

import numpy as np
from scipy.interpolate import CubicSpline
from scipy.spatial.transform import Rotation

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'hair07'))
from engine import build,controls,unit,simulate,face_guard
from drive import benchmark
from strain import constraints,project_edges
from measure import norm

CFG=json.loads((HERE/'presets.json').read_text())


def settings(key,overrides=None):
    values=dict(zip(CFG['control_order'],CFG[key],strict=True))
    values.update(overrides or {})
    prox=values.pop('proximal')
    if type(prox) is not int or not 1<=prox<=10:
        raise ValueError('integer proximal level required')
    return {**controls(values),'proximal':prox}


def setup(root):
    p=json.loads((root/'profile.json').read_text())
    # The primary scalp remains fixed. Explicitly promote mapped free nape ribbons.
    names=json.loads((root/'analysis.json').read_text())
    nape=[v['id'] for k,v in names.items() if k.split('.')[0]=='nape']
    return prepare(root,p,nape)


def prepare(root,p,nape):
    a=np.load(root/'attrs.npz')
    idx=np.flatnonzero(a['region']>=0)
    x=np.load(root/'B-geom.npz')['x'][idx].astype(float)
    for label in nape:
        p['regions']['scalp'].remove(label)
        p['regions'].setdefault('wisp',[]).append(label)
    path=root/'groom.npz'
    groups=build(x,a['region'][idx],a['root_tip'][idx],p,
                 np.load(path) if path.exists() else None,n=CFG['stations'])
    for g in groups:
        g['role']='nape' if g['label'] in nape else g['kind']
    return p,groups,idx,x


def law(groups,p,props,loads,twist):
    """Independent positional and angular boundary. Never modify the zero inverse mass."""
    s=np.linspace(0,1,loads.shape[1])
    for j,g in enumerate(groups):
        if not loads[j,-1]:
            continue
        role=g['role']
        hinge,end,exponent,bend,_,torque=CFG['profiles'][role]
        v=props[j]
        cfg=p['controls']
        proximal=p.get('proximal_by_role',{}).get(role,p['proximal'])
        if type(proximal) is not int or not 1<=proximal<=10:
            raise ValueError('invalid regional proximal level')
        # Apply the control to the first third, without changing distal material values.
        transition=np.exp(-(s/.33)**2)
        factor=2**((6-proximal)/6)
        spread=(cfg['independence']-5)/5
        direction=unit(np.diff(g['bind'],axis=0))
        curvature=norm(np.diff(direction,axis=0)).sum()
        aspect=g['width']/g['length']
        shape=np.clip((aspect/.068)**.22*(1+.12*(curvature-1.2)),.65,1.40)
        scale=(hinge*(1-s)+end*s)*factor**transition*shape**(.18+.82*spread)
        v[:,1]*=scale
        v[:,2]*=scale
        v[:,3]*=bend*factor**transition
        v[:,5]*=.56 if role!='nape' else 0
        v[:,7]*=1.6
        loads[j]=loads[j,-1]*s**exponent
        twist[j]=twist[j,-1]*s**.72*torque


def project(groups,d,theta,p):
    """Rotate local radial offsets. Taper rotation over a width-scaled root collar."""
    out=np.zeros((len(d),sum(len(g['ids']) for g in groups),3),'f')
    s=np.linspace(0,1,d.shape[2])
    for j,g in enumerate(groups):
        if g['kind'] in ('scalp','braid'):
            continue
        u=g['u']
        bind=g['bind']
        ax=unit(np.gradient(bind,axis=0))
        tangent=unit(np.gradient(bind+d[:,j],axis=1))
        weight=CFG['profiles'][g['role']][4]
        rotation=weight*np.cross(ax,tangent)+tangent*theta[:,j,:,None]
        collar=np.clip(1.4*g['width']/g['length'],.09,.34)
        rot=CubicSpline(s,rotation,axis=1)(u)*np.tanh(u/collar)[None,:,None]
        offset=g['offset']
        result=CubicSpline(s,d[:,j],axis=1)(u)
        result+=Rotation.from_rotvec(rot.reshape(-1,3)).apply(
            np.broadcast_to(offset,rot.shape).reshape(-1,3)).reshape(rot.shape)-offset
        out[:,g['ids']]=result
    return face_guard(groups,out,p)


def configure(p,c):
    return {**p,'controls':{k:v for k,v in c.items() if k!='proximal'},'proximal':c['proximal']}


def evaluate(root,groups,p,hz):
    h,b=benchmark(hz,np.array(p['pivot']))
    return simulate(groups,p,h,b,hz,True,root/'rod.so',profile_law=law)


def topology(root,p,idx):
    m=np.load(root/'B-geom.npz')
    faces=m['f'][np.isin(m['s'],p['layers'])]
    if not np.isin(faces,idx).all():
        raise ValueError('unmapped hair')
    return np.searchsorted(idx,faces)


def run(root,key):
    start=time.process_time()
    if key not in ('C1','C2','C3'):
        raise ValueError('unknown full-length preset')
    config,g,idx,x=setup(root)
    p=configure(config,settings(key))
    state=constraints(x,topology(root,p,idx),g,p)
    for hz in [120,60]:
        def rebuild():
            d,t,q=evaluate(root,g,p,hz)
            scale=hz//30
            raw=project(g,d[::scale],t[::scale],p)
            mesh=project_edges(raw,state)
            return d,t,q,mesh
        d,t,q,mesh=rebuild()
        for a,b in zip((d,t,q,mesh),rebuild()):
            np.testing.assert_array_equal(a,b)
        if not np.isfinite(mesh).all() or mesh[0].any():
            raise ValueError('rest or stability violation')
        np.savez(root/f'{key}{hz}.npz',guide=d,theta=t,contacts=q)
        np.save(root/f'{key}{hz}.npy',mesh)
        print(key,hz,'deterministic, peak mm',norm(mesh).max()*1000,flush=True)
    stats=dict(cpu_s=time.process_time()-start,rss_mib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,
               settings=settings(key),deterministic=True)
    (root/f'{key}-solve.json').write_text(json.dumps(stats,indent=2))


if __name__=='__main__':
    for key in sys.argv[2:]:
        run(Path(sys.argv[1]),key)
