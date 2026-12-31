"""Run each case in a fresh process. Store local bakes outside Git."""
import json
import resource
import time
import sys
import subprocess
from pathlib import Path
import numpy as np
from engine import CFG, Legacy, Reduced, Fixture, poses, extract, bake, old
from constraints import Projected

BACKENDS = dict(A=Legacy,B=Reduced,C=Projected)
norm = lambda x: np.linalg.norm(x,axis=-1)


def strain(m, x):
    i,j = m.edges.T
    return abs(norm(x[:,i]-x[:,j])/norm(m.bind[i]-m.bind[j])-1)


def lag_ms(u,v,hz):
    # Positive lag means that v follows u. Restrict to +/- 250 ms.
    a,b = u-u.mean(),v-v.mean()
    if min(np.std(a),np.std(b))<1e-9:
        return None
    n = len(a)-1
    k = hz//4
    return round((np.argmax(np.correlate(b,a,'full')[n-k:n+k+1])-k)*1000/hz,3)


def metrics(m,d,p,r,hz,case):
    x = m.bind+d
    v = old.ref._volumes(x,m.centers,m.shells)
    e = strain(m,x)
    flipped = 0
    for c,t in zip(m.centers,m.shells):
        flipped += int((np.linalg.det(x[:,t]-c)<=0).sum())
    # Inertial signal at center of first patch, local to carrier.
    center = p+r@m.centers[0]
    load = -np.einsum('fi,fij->fj',np.diff(center,n=2,axis=0)*hz**2,r[1:-1])
    axis = int(np.argmax(np.std(load,axis=0)))
    ids = m.ids[0]
    tip = d[:,ids[m.depth[ids]>.8],axis].mean(1)
    mid = d[:,ids[(m.depth[ids]>.3)&(m.depth[ids]<.7)],axis].mean(1)
    amp = norm(d).max(1)*1000
    stop = .9 if case=='turn_stop' else 1.5
    active = np.flatnonzero(amp>CFG['settle_mm'])
    settle = 0 if not len(active) else max(0,(active[-1]+1)/hz-stop)
    if case in ('rest','loop') or (len(active) and active[-1]==len(d)-1):
        settle = None
    step = norm(np.diff(d,axis=0))
    loop = case=='loop'
    return dict(peak_mm=amp.max(),xyz_mm=abs(d).max((0,1))*1000,
                translation_rms_mm=np.sqrt(np.mean(norm(d[:,ids].mean(1))**2))*1000,
                local_rms_mm=np.sqrt(np.mean(norm(d[:,ids]-d[:,ids].mean(1,keepdims=True))**2))*1000,
                pin_mm=norm(d[:,m.gate==0]).max()*1000,
                axis='xyz'[axis],lag_ms=lag_ms(load[:,axis],tip[1:-1],hz),
                mid_to_tip_ms=lag_ms(mid,tip,hz),settle_s=settle,tail_mm=amp[-1],
                vol_error_pct=abs(v/(CFG['volume_ml']*1e-6)-1).max()*100,
                strain_pct=e.max()*100,p99_pct=np.percentile(e,99)*100,
                inverted=flipped,penetration_mm=max(0,m.floor-x[:,:,1].min())*1000,
                max_step_mm=step.max()*1000,loop_step_mm=norm(d[0]-d[-1]).max()*1000 if loop else None,
                loop_velocity_jump_m_s=norm((d[1]-d[0])-(d[0]-d[-1])).max()*hz if loop else None)


def run(out,key,case,hz):
    m = Fixture()
    pos,q,window = poses(case,hz)
    p,r = extract(pos,q,hz)
    start = time.process_time()
    d = BACKENDS[key]().solve(m,p,r,hz)
    cpu = time.process_time()-start
    rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
    local = bake(d,hz,window)
    np.save(out/f'{key}-{case}-{hz}.npy',local)
    result = metrics(m,d[window],p[window],r[window],hz,case)
    if case=='loop':
        result['cycle_mismatch_mm'] = 1000*norm(d[window.stop]-d[window.start]).max()
    result.update(backend=key,case=case,hz=hz,cpu_s=cpu,peak_rss_MiB=rss,samples=len(d))
    print(json.dumps(result,default=lambda v:v.tolist(),allow_nan=False))


if __name__=='__main__':
    out = Path(sys.argv[1]).resolve()
    if len(sys.argv)>2:
        run(out,sys.argv[2],sys.argv[3],int(sys.argv[4]))
    else:
        from concurrent.futures import ThreadPoolExecutor
        out.mkdir(exist_ok=False)
        def task(args):
            return json.loads(subprocess.check_output([sys.executable,__file__,str(out),*args]))
        jobs = [(k,c,str(h)) for k in BACKENDS for c in CFG['cases'] for h in CFG['hz']]
        with ThreadPoolExecutor(4) as pool:
            rows = list(pool.map(task,jobs))
        for row in rows:
            path = f"{row['backend']}-{row['case']}"
            a,b = [np.load(out/f'{path}-{h}.npy') for h in CFG['hz']]
            row['rate_delta_peak_mm'] = norm(a-b).max()*1000
        (out/'results.json').write_text(json.dumps(rows,indent=2,allow_nan=False)+'\n')
