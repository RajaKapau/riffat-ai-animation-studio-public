"""Extract group sections and back off excessive strain before adding a relative key."""
from pathlib import Path
import sys
import json
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair04'))
from geometry import groups, describe, deform


def norm(x):
    return np.linalg.norm(x,axis=-1)


def sections(a):
    path=a['centers']
    xyz=a['p']@a['frame'].T
    bins=[]
    for t in np.linspace(.05,.95,10):
        q=xyz[abs(a['t']-t)<=.075,:2]
        if len(q)<3:
            continue
        v=np.linalg.eigh(np.cov(q.T))[1][:,-1]
        bins.append([t,*np.ptp(q,axis=0),float(np.arctan2(v[1],v[0])%np.pi)])
    v=np.diff(path,axis=0)
    tangents=v/np.maximum(norm(v)[:,None],1.e-10)
    return dict(root_m=path[0].tolist(),axis=a['frame'][2].tolist(),samples=bins,
                length_m=float(norm(v).sum()),turn_rad=float(norm(np.diff(tangents,axis=0)).sum()),
                envelope_m3=float(np.mean([w*h*np.pi/4 for _,w,h,_ in bins])*a['length']) if bins else None)


def normals(x,f):
    p=x[f]
    return np.cross(p[:,1]-p[:,0],p[:,2]-p[:,0])


def run(root):
    m=dict(np.load(root/'mesh.npz'))
    cfg=json.loads((root/'mapping.json').read_text())
    d=json.loads((root/'blueprint.json').read_text())
    mapping,labels=groups(m,cfg)
    src=np.load(root/'positions.npz')
    assert np.array_equal(labels,src['labels'])
    x=m['x']=src['B'].astype(float)
    result=x.copy()
    t=np.zeros(len(x))
    direction=np.zeros_like(x)
    info={}
    f=m['faces']
    for j,(name,g) in enumerate(mapping.items()):
        ctrl=d['enhance'].get(name)
        ids=g['vertices']
        if ctrl:
            g['anchor']=ctrl['anchor']
        a=describe(m,g)
        t[ids]=a['t']
        faces=f[(labels[f]==j).any(1)]
        edges=np.vstack([faces[:,[i,i-1]] for i in range(3)])
        def lengths():
            return norm(result[edges[:,0]]-result[edges[:,1]])
        base=lengths()
        n=normals(x,faces)
        for gain in ([1.,.65,.35,.15,0.] if ctrl else [0.]):
            result[ids]=deform(a,ctrl or {},gain)
            nn=normals(result,faces)
            strain=float(np.max(abs(lengths()-base)/np.maximum(base,1.e-5),initial=0))
            if strain<.18 and not ((np.sum(nn*n,axis=1)<=0)&(norm(n)>1.e-13)).any():
                break
        else:
            raise ValueError('cannot isolate unsafe group '+name)
        b=describe(dict(m,x=result),g)
        flow=np.gradient(b['centers'],axis=0)[np.rint(b['t']*20).astype(int)]
        direction[ids]=flow/np.maximum(norm(flow)[:,None],1.e-12)
        info[name]=dict(id=j,region=g['region'],gain=gain,strain=strain,
                        peak_mm=float(norm(result[ids]-x[ids]).max()*1000),
                        A=sections(a),B=sections(b))
    np.savez(root/'enhanced.npz',x=result,t=t,flow=direction)
    (root/'analysis.json').write_text(json.dumps(info,indent=2))


if __name__=='__main__':
    run(Path(sys.argv[1]))
