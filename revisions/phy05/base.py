"""Resolve synthetic proxy motion through the immutable PHY-03/04 implementations."""
from pathlib import Path
import sys
import numpy as np
import json

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(HERE.parent/'phy04'))
import fixture as f
import internal
import benchmark as qc

p3 = f.p3


def general(m,g,gain):
    if gain==1.:
        return g
    x = m.bind+gain*g
    p3.contact(m,x)
    return p3.restore_volume(m,x)


def residual(m,g,hz,ratio,width):
    if ratio==0 or width==0 or not g.any():
        return np.zeros_like(g)
    if width==.019 and ratio==2:
        return internal.dual(m,g,hz)[0]
    u = internal.membrane(m,g,hz,1.83/3,width)
    for side,ids in enumerate(m.ids):
        c = f.center(m,side)
        amp = internal.peak(u[:,c])
        u[:,ids] *= ratio*internal.peak(g[:,c])/amp if amp>1e-9 else 0.
    return internal.constrain(m,g,u)


def area(m,u):
    """Equivalent moving surface area in mm², dual-cell mass times relative peak squared."""
    tri = m.shells[0]
    a,b,c = m.bind[tri].transpose(1,0,2)
    weights = np.bincount(tri.ravel(),weights=np.repeat(np.linalg.norm(np.cross(b-a,c-a),axis=1)/6,3))
    amp = np.linalg.norm(u[:,m.ids[0]],axis=2).max(0)
    return 1e6*weights@((amp/amp.max())**2) if amp.max()>1e-10 else 0.


def cache(root,hz):
    import hashlib
    meta = json.loads((ROOT/'validation/phy04.json').read_text())
    expected = next(x['shared_general_sha256'] for x in meta['trials']
                    if x['hz']==hz and x['case']=='combined')
    g = np.load(root/f'combined-{hz}.npz')['general']
    if hashlib.sha256(g.tobytes()).hexdigest()!=expected:
        raise ValueError('wrong PHY-04 input')
    return g

REGISTRY = json.loads((ROOT/'knowledge/registries/artist.json').read_text())['dual_scale']
REFERENCE = REGISTRY['preset']['levels']


def resolve(m,levels,*,extreme=False):
    if set(levels)!=set(REGISTRY['controls']):
        raise ValueError('require GMI, IMI, IMA')
    values = {}
    for key,level in levels.items():
        if level=='OFF':
            values[key]=0.
            continue
        if type(level)!=int or not 1<=level<=20 or (level>10 and extreme is not True):
            raise ValueError('require integer 1–10, explicitly enabled 11–20 or OFF')
        values[key]=REGISTRY['levels'][str(level)][key]
    available = []
    for s,ids in enumerate(m.ids):
        front = ids[(m.depth[ids]>.8)&(m.gate[ids]>0)]
        available.append(1000*internal.peak(m.bind[front]-m.bind[f.center(m,s)]))
    cap = min(available)
    sigma = min(cap,values['IMA'])
    return dict(requested=levels,model_targets=values,effective_sigma_mm=sigma,
                saturated=sigma<values['IMA'],front_radius_mm=cap,
                extreme=any(v!='OFF' and v>10 for v in levels.values()))


def evaluate(m,g,hz,levels,*,extreme=False):
    info = resolve(m,levels,extreme=extreme)
    targets = info['model_targets']
    a = general(m,g,targets['GMI'])
    u = residual(m,a,hz,targets['IMI'],info['effective_sigma_mm']/1000)
    return a,u,info


def certify(m,a,u):
    result = {}
    for name,d in [('general',a),('combined',a+u)]:
        row = qc.geometry(m,d)
        try:
            qc.check(row)
            row['safe']=True
        except ValueError:
            row['safe']=False
        result[name]=row
    return result
