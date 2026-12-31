"""Reuse archived PHY-02 C as A. Keep all new measurements at native sampling rates."""
from concurrent.futures import ProcessPoolExecutor
from model import (Path, sys, np, prev, CASES, archived, load_field, motion,
                   project, Coupled, measure, dump, HERE, json)


def run(job):
    root,case,hz = job
    m = prev.Fixture()
    p,r,w = motion(case,hz)
    raw = load_field(root,case,hz,m)
    a = archived(case,hz)
    for key in ('cpu_s','peak_rss_MiB','samples'):
        a.pop(key)
    a['backend']='A'
    rows = [a]
    for key in ('B','C'):
        d = project(m,raw,hz) if key=='B' else Coupled().integrate(m,raw,hz)
        row = measure(m,d,p,r,hz,w,case)
        row['backend'] = key
        rows.append(row)
        np.save(root/f'{key}-{case}-{hz}.npy',prev.bake(d,hz,w))
    print(case,hz,rows[-1].get('loop_2hz'),rows[-1]['peak_mm'],rows[-1]['strain_pct'],flush=True)
    return rows


def ablate(job):
    root, xpbd, volume = job
    m = prev.Fixture()
    p,r,w = motion('combined',120)
    d = Coupled().integrate(m,load_field(root,'combined',120,m),120,xpbd=xpbd,volume=volume)
    return dict(xpbd=xpbd,volume=volume,**measure(m,d,p,r,120,w,'combined'))


if __name__=='__main__':
    root = Path(sys.argv[1])
    jobs = [(root,c,h) for c in CASES for h in (60,120)]
    with ProcessPoolExecutor(4) as pool:
        rows = [r for batch in pool.map(run,jobs) for r in batch]
        tests = list(pool.map(ablate,[(root,False,False),(root,True,False),(root,False,True)]))
    for row in rows:
        k,c = row['backend'],row['case']
        if k!='A':
            x,y = [np.load(root/f'{k}-{c}-{h}.npy') for h in (60,120)]
            row['rate_delta_peak_mm'] = 1000*np.linalg.norm(x-y,axis=2).max()
        if (k,c,row['hz'])==('C','combined',120):
            tests.append(dict(xpbd=True,volume=True,**row))
    dump(root/'results.json',dict(calibration=json.loads((root/'screen.json').read_text()),
         mapping=json.loads((root/'maps.json').read_text()),ablation=tests,benchmark=rows))
