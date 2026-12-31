"""Controlled material screen using saved reduced inputs. No repeated PHY-02 solve."""
from concurrent.futures import ProcessPoolExecutor
from model import prev, Path, sys, CONFIG, motion, load_field, measure, Coupled, dump

def probe(job):
    root,case,ratio = job
    cfg = dict(CONFIG,depth_power=4,front_mass_ratio=ratio,damping_ratio=.65)
    m = prev.Fixture()
    p,r,w = motion(case,60)
    raw = load_field(root,case,60,m)
    d = Coupled(cfg).integrate(m,raw,60)
    row = measure(m,d,p,r,60,w,case)
    return dict(front_mass_ratio=ratio,**row)

if __name__=='__main__':
    root = Path(sys.argv[1])
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(probe,[(root,c,v) for v in (3.,4.) for c in ('combined','loop')]))
    dump(root/'probe.json',rows)
    for x in rows:
        print(x['front_mass_ratio'],x['case'],x.get('loop_2hz'),x['mid_to_tip_ms'],x['tail_mm'],x['strain_pct'])
