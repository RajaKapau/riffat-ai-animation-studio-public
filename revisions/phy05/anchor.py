from concurrent.futures import ProcessPoolExecutor
from base import f, p3, Path, sys, cache, general, residual, area


def measure(job):
    root,k,level = job
    m = p3.prev.Fixture()
    g = general(m,cache(root,120),10/level if k=='GMI' else 1.)
    u = residual(m,g,120,20/level if k=='IMI' else 2.,level/1000 if k=='IMA' else .019)
    return dict(control=k,anchor_or_min_mm=level,peak_strain_pct=100*p3.strain(m,m.bind+g+u).max(),
                area_mm2=area(m,u))


if __name__=='__main__':
    with ProcessPoolExecutor(3) as pool:
        jobs = [(Path(sys.argv[1]),k,l) for k in ['GMI','IMI','IMA']
                for l in ([11,12,13,14,15] if k=='IMA' else [6,7,8,9])]
        result = list(pool.map(measure,jobs))
    p3.dump(Path(sys.argv[2])/'anchors.json',result)
    print(result)
