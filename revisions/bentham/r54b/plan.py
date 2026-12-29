"""Prepare four variants from the captured armature, without modifying source assets."""
from pathlib import Path
import json, time, re, sys, hashlib
import numpy as np
from dynamics import response, compose, paths
from strain import project

def groups(data,cfg):
    v,b,w=data['weights'].T
    count=np.bincount(b.astype(int),minlength=len(data['names']))
    names=data['names'].tolist()
    seen=set()
    for key,group in cfg['families'].items():
        ids=np.array([j for j,name in enumerate(names) if re.match(group['pattern'],name) and count[j]],int)
        if not len(ids) or seen.intersection(ids):
            raise ValueError(key)
        seen.update(ids)
        if np.any(data['constraints'][ids]) or not np.all(data['quaternion'][ids]) or data['locks'][ids].any():
            raise ValueError('Inspect constraints or rotation mode '+key)
        if group['mount']=='AUTO':
            parents=data['parent']
            carriers=np.array([parents[p[0]] for p in paths(parents,ids).values()])
            for j in np.unique(carriers):
                yield key,ids[carriers==j],j
        else:
            yield key,ids,names.index(group['mount'])

def solve(data,poses,cfg,tag):
    n=cfg['frames']
    assert n==len(poses['mats'])
    preset=cfg['presets'][tag]
    labels=[]; indices=[]; parts=[]; meta=[]
    for key,ids,carrier in groups(data,cfg):
        block=cfg['families'][key]
        local,hz,zeta,lag,cap=response(data,poses,block,preset,ids,carrier,cfg['fps'],cfg['steps'])
        gate=np.ones(n)
        for a,b,floor,fade in cfg['guard'].get(tag,{}).get(key,[]):
            d=np.maximum(0,np.maximum(a-np.arange(1,n+1),np.arange(1,n+1)-b))
            gate=np.minimum(gate,1-(1-floor)*np.exp(-.5*(d/fade)**2))
        local*=gate[:,None,None]
        keep=cap>0
        indices.extend(ids[keep]); labels.extend([key]*keep.sum());parts.append(local[:,keep])
        meta.append(np.stack([hz,zeta,lag,cap],axis=1)[keep])
    ids=np.array(indices)
    rv=np.concatenate(parts,axis=1)
    if preset.get("strain"):
        strength=np.array([preset["strain"].get(k,0.) for k in labels])
        rv=project(data,ids,rv,np.radians(np.concatenate(meta)[None,:,3]),strength)
    q=compose(poses['rot'][:,ids],rv).astype('f')
    assert np.isfinite(q).all()
    return dict(ids=ids,names=data['names'][ids],family=labels,rot=q,delta=rv,stats=np.concatenate(meta))

def run(work,profile,tags):
    data=dict(np.load(work/'geometry.npz'))
    poses=dict(np.load(work/'A/poses.npz'))
    cfg=json.loads(profile.read_text())
    folder=work/'plans'
    folder.mkdir(exist_ok=True)
    result={}
    for tag in tags:
        t=time.monotonic()
        plan=solve(data,poses,cfg,tag)
        elapsed=time.monotonic()-t
        again=solve(data,poses,cfg,tag)
        assert all(np.array_equal(a,again[k]) for k,a in plan.items())
        np.savez_compressed(folder/(tag+'.npz'),**plan)
        result[tag]=dict(solve_seconds=round(elapsed,3),controls=len(plan['ids']),
              sha256=hashlib.sha256(plan['rot'].tobytes()).hexdigest(),exact_repeat=True)
        print(tag,result[tag],flush=True)
    (work/'solve.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__':
    run(Path(sys.argv[1]),Path(sys.argv[3]) if len(sys.argv)>3 else Path(__file__).parent/'profiles/bentham.json',sys.argv[2] if len(sys.argv)>2 else 'BCD')
