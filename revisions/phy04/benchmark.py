"""Paired PHY-04 comparison. No displacement rescaling in the visual bake."""
import json
import hashlib
from fixture import (CASES, RATES, Path, ProcessPoolExecutor, np, p3, sys, STOP,
                     center, envelope)
from internal import dual, peak, SETTINGS


def geometry(m,d):
    x = m.bind+d
    e = p3.strain(m,x)
    if not np.isfinite(x).all():
        raise ValueError('non-finite geometry')
    v = p3.prev.old.ref._volumes(x,m.centers,m.shells)
    flips = sum(int((np.linalg.det(x[:,t]-c)<=0).sum())
                for c,t in zip(m.centers,m.shells))
    return dict(peak_mm=1000*peak(d),max_strain_pct=100*e.max(),
                p99_strain_pct=100*np.percentile(e,99),
                volume_error_pct=100*abs(v/.0004-1).max(),inversions=flips,
                pin_mm=1000*peak(d[:,m.gate==0]),
                penetration_mm=1000*max(0,m.floor-x[:,:,1].min()))


def check(row):
    if (row['inversions'] or row['pin_mm']>1e-8 or row['penetration_mm']>1e-7
            or row['volume_error_pct']>1e-5 or row['max_strain_pct']>41):
        raise ValueError(f'geometry gate failed: {row}')


def regions(m,s,u,hz):
    ids = m.ids[s]
    radius = np.linalg.norm(m.bind[ids]-m.bind[center(m,s)],axis=1)*1000
    # Fixed radial bins on rest mesh. Mean magnitude avoids directional cancellation.
    rows = []
    for low,high in [(-1,1),(1,30),(30,50),(50,60),(60,70),(70,100)]:
        selected = ids[(radius>low)&(radius<=high)]
        a = np.linalg.norm(u[:,selected],axis=2).mean(1)*1000
        t = int(np.argmax(a>.1*a.max())) if a.max()>1e-8 else None
        rows.append(dict(through_mm=high,count=len(selected),peak_mm=a.max(),onset_sample=t,
                         peak_time_s=int(a.argmax())/hz))
    return rows


def detail(m,s,g,u,hz,gain):
    i = center(m,s)
    a,b = envelope(g[:,i],hz),envelope(u[:,i],hz)
    if not a['settle_s'] or not b['settle_s']:
        raise ValueError('settling censored, extend capture')
    start = round((a['settle_s']+STOP)*hz)
    return dict(side=s,center=int(i),gain=gain,general=a,internal=b,
                intensity=b['peak_mm']/a['peak_mm'],persistence=b['settle_s']/a['settle_s'],
                extra_s=b['settle_s']-a['settle_s'],
                residual_after_general_mm=1000*peak(u[start:,i]),
                residual_centroid_mm=1000*peak(u[:,m.ids[s]].mean(1)),
                regions=regions(m,s,u,hz))


def solve(job):
    root,case,hz = job
    m = p3.prev.Fixture()
    g = np.load(root/f'{case}-{hz}.npz')['general']
    g.setflags(write=False)
    u,gains = dual(m,g,hz)
    a,b = geometry(m,g),geometry(m,g+u)
    check(a)
    check(b)
    sides = [detail(m,s,g,u,hz,gains[s]) for s in range(2)]
    if any(row['residual_centroid_mm']>1e-7 for row in sides):
        raise ValueError('unbalanced residual')
    np.save(root/f'residual-{case}-{hz}.npy',u)
    return dict(case=case,hz=hz,shared_general_sha256=hashlib.sha256(g.tobytes()).hexdigest(),
                A=a,B=b,internal_peak_mm=peak(u)*1000,blocks=sides)


def rate_error(root,case):
    pairs = []
    for hz in RATES:
        g = np.load(root/f'{case}-{hz}.npz')['general'][::hz//30]
        u = np.load(root/f'residual-{case}-{hz}.npy')[::hz//30]
        pairs.append([g,u,g+u])
    return {name:1000*peak(a-b) for name,a,b in zip(('A','residual','B'),*pairs)}


if __name__=='__main__':
    root = Path(sys.argv[1])
    with ProcessPoolExecutor(3) as pool:
        rows = list(pool.map(solve,[(root,c,h) for c in CASES for h in RATES]))
    out = dict(base='48e32d95b07cd985941974dbfcc202d0ce1fadbd',controls=SETTINGS,
               schema='PHY04/1',artist_approval='PENDING',scope='synthetic only',
               regional_trial=json.loads((root/'assessment.json').read_text()),
               measures=dict(intensity='peak norm of projected B-A / peak norm A at front center',
                             settle='seconds since 0.7 s until below 5% of own peak through end; >=0.25 s hold',
                             persistence='internal settle / general settle',
                             onset='first native sample above 10% of own regional peak'),
               trials=rows,rate_delta_peak_mm={c:rate_error(root,c) for c in CASES})
    p3.dump(root/'phy04.json',out)
