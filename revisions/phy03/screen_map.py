"""Save only selected NatuPy inputs outside the repository."""
from concurrent.futures import ProcessPoolExecutor
from model import (Path, sys, np, prev, motion, controls, transfer, project,
                   measure, dump, CASES, CONFIG)


def sample(job):
    root, case, hz = job
    m = prev.Fixture()
    p,r,w = motion(case,hz)
    data = controls(p,r,hz,CONFIG['softness'],CONFIG['damping'])
    np.savez(root/f'{case}-{hz}.npz',rest=data[0],values=data[1])
    results = []
    if case in ('combined','loop') and hz==60:
        for kind in ('gaussian','compact','depth'):
            raw = transfer(m,*data,kind)
            field = project(m,raw,hz)
            row = measure(m,field,p,r,hz,w,case)
            i,j = m.edges.T
            # Variation of the mobile field independent of the overall gain.
            mobile = (m.gate[i]>.9)&(m.gate[j]>.9)
            diff = raw[w,i[mobile]]-raw[w,j[mobile]]
            row['neighbor_contrast'] = np.sqrt(np.mean(diff**2)/np.mean(raw[w,m.gate>.9]**2))
            row['mapping'] = kind
            results.append(row)
            print(kind,case,row['neighbor_contrast'],row['local_rms_mm'],row['strain_pct'],
                  row.get('loop_2hz'),flush=True)
    return results


if __name__=='__main__':
    root = Path(sys.argv[1])
    jobs = [(root,c,h) for h in (60,120) for c in ('combined','loop',*CASES[:-3],'periodic')]
    with ProcessPoolExecutor(4) as pool:
        dump(root/'maps.json',[row for batch in pool.map(sample,jobs) for row in batch])
