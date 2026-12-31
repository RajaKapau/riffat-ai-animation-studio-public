"""Factorial screen with the unchanged PHY-02 spatial and projection stages."""
from concurrent.futures import ProcessPoolExecutor
from itertools import product
from model import prev, archived, motion, controls, transfer, project, measure, dump
import sys


def screen(pair):
    s,d = pair
    if pair==(1,1):
        row = archived('combined',60)
    else:
        m = prev.Fixture()
        p,r,w = motion('combined',60)
        field = transfer(m,*controls(p,r,60,s,d),'gaussian')
        row = measure(m,project(m,field,60),p,r,60,w,'combined')
    return dict(softness=s,damping=d,**{k:row[k] for k in (
        'peak_mm','local_rms_mm','lag_ms','mid_to_tip_ms','settle_s','tail_mm',
        'strain_pct','inverted','pin_mm','vol_error_pct','penetration_mm')})


if __name__=='__main__':
    with ProcessPoolExecutor(4) as pool:
        rows = list(pool.map(screen,product([1,1.5,2],[.25,.5,.75,1])))
    dump(sys.argv[1],rows)
    for row in rows:
        print(*[round(v,4) if v is not None else '-' for v in row.values()])
