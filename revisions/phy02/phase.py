"""Sub-sample phase estimate for the known 2 Hz loop from 30 fps bakes."""
import json
import sys
from pathlib import Path
import numpy as np
from engine import Fixture, CFG


def estimate(d,m):
    ids = m.ids[0]
    y = d[:,ids,1]
    t = np.arange(len(y))/CFG['fps']
    harmonic = 2*np.exp(-4j*np.pi*t)@y/len(y)
    depth = m.depth[ids]
    mid = harmonic[(depth>.3)&(depth<.7)].mean()
    front = harmonic[depth>.8].mean()
    if min(abs(mid),abs(front)) < 1e-9:
        raise ValueError('unresolved phase')
    return dict(mid_mm=abs(mid)*1000,front_mm=abs(front)*1000,
                phase_lag_deg=-np.angle(front/mid,deg=True),
                phase_lag_ms=-np.angle(front/mid)*1000/(4*np.pi))


if __name__=='__main__':
    root = Path(sys.argv[1])
    m = Fixture()
    rows = json.loads((root/'results.json').read_text())
    for r in rows:
        if r['case']=='loop':
            r['loop_2hz'] = estimate(np.load(root/f"{r['backend']}-loop-{r['hz']}.npy"),m)
    print(json.dumps(rows,indent=2,allow_nan=False))
