"""One-factor physical calibration. No render or post-simulation amplitude edits."""
import json
from pathlib import Path
import sys

import numpy as np
from drive import benchmark
from engine import REG, simulate
from solve import source


def norm(a):
    return np.linalg.norm(a,axis=-1)


def differences(trajectory):
    # Each row is one clump, flattened over time and xyz. Normalize independently.
    rows=trajectory.swapaxes(0,1).reshape(trajectory.shape[1],-1)
    rows=rows[norm(rows)>1e-6]
    unit=rows/norm(rows)[:,None]
    return float(np.mean(1-(unit@unit.T)[np.triu_indices(len(unit),1)]))


def response(g,delta,twist,hz):
    tail=[j for j,v in enumerate(g) if v['kind'] in ('tail','secondary')]
    tip=delta[:,tail,-1]
    curve=np.diff(delta,n=2,axis=2)
    a=norm(tip)
    return dict(peak_mm=float(a.max()*1000),rms_mm=float(np.sqrt((a**2).mean())*1000),
                recovery_rms_mm=float(np.sqrt((a[int(3.4*hz):]**2).mean())*1000),
                internal_bend_mm=float(norm(curve).mean()*1000),
                twist_deg=float(np.degrees(abs(twist).max())),dispersion=differences(tip))


def calibrate(root):
    p,g,_=source(root)
    H,D=benchmark(60,np.array(p['pivot']))
    out={}
    cache={}
    for key in REG['controls']:
        out[key]={}
        for level in range(1,11):
            controls={**p['controls'],key:level}
            identity=tuple(sorted(controls.items()))
            if identity not in cache:
                d,t,_=simulate(g,{**p,'controls':controls},H,D,60,True,root/'rod.so')
                cache[identity]=response(g,d,t,60)
            out[key][level]=cache[identity]
        print(key,flush=True)
    (root/'calibration.json').write_text(json.dumps(out,indent=2,allow_nan=False))


if __name__=='__main__':
    calibrate(Path(sys.argv[1]))
