"""Paired one-factor sweeps. No automatic fallback or intensity clipping."""
from concurrent.futures import ProcessPoolExecutor
import time
from base import (Path, sys, np, json, f, qc, p3, cache, evaluate, area, certify,
                  REFERENCE, REGISTRY, internal)


def sample(job):
    previous,root,hz,levels = job
    m = p3.prev.Fixture()
    g = cache(previous,hz)
    t = time.process_time()
    a,u,info = evaluate(m,g,hz,levels,extreme=True)
    elapsed = time.process_time()-t
    quality = certify(m,a,u)
    safe = all(v['safe'] for v in quality.values())
    ids = m.ids[0]
    c = f.center(m)
    general = f.envelope(a[:,c],hz)
    local = f.envelope(u[:,c],hz)
    if levels==REFERENCE:
        np.testing.assert_array_equal(a,g)
        np.testing.assert_allclose(u,np.load(previous/f'residual-combined-{hz}.npy'),rtol=0,atol=1e-13)
    np.savez(root/file(hz,levels),a=a[::hz//30],u=u[::hz//30])
    return dict(**info,hz=hz,postprocess_cpu_s=elapsed,quality=quality,
                status='PASS' if safe else 'UNSAFE / BLOCK BAKE',
                effective_GMI=general['peak_mm']/(1000*internal.peak(g[:,c])),
                effective_IMI=local['peak_mm']/general['peak_mm'] if general['peak_mm'] else None,
                effective_IMA_mm2=area(m,u),general_center=general,internal_center=local,
                centroid_drift_mm=1000*internal.peak(u[:,ids].mean(1)),
                regions=qc.regions(m,0,u,hz))


def file(hz,levels):
    return '-'.join([str(hz),*(str(levels[k]) for k in REGISTRY['controls'])])+'.npz'


def profiles():
    yield REFERENCE
    for k in REFERENCE:
        for l in (1,3,5,7,10,15,20):
            if l!=REFERENCE[k]:
                yield dict(REFERENCE,**{k:l})
    for l in (10,20):
        yield dict.fromkeys(REFERENCE,l)


if __name__=='__main__':
    prior,root = map(Path,sys.argv[1:])
    jobs = [(prior,root,h,l) for l in profiles() for h in (60,120)]
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(sample,jobs))
    for row in rows:
        with np.load(root/file(60,row['requested'])) as a,np.load(root/file(120,row['requested'])) as b:
            row['peak_rate_error_mm'] = 1000*internal.peak((a['a']+a['u'])-(b['a']+b['u']))
    p3.dump(root/'sweep.json',rows)
