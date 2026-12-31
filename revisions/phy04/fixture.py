"""PHY-04 synthetic carrier moves and unchanged General reference."""
from pathlib import Path
import sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'phy03'))
import model as p3

CASES = ('lateral','vertical','combined')
RATES = (60,120)
STOP = .7
SECONDS = 6


def stimulus(case,hz):
    if case not in CASES or hz not in RATES:
        raise ValueError('invalid trial')
    t = np.arange(hz*SECONDS)/hz
    u = np.clip((t-.3)/.4,0,1)
    pulse = (np.sin(np.pi*u)**4)[:,None]
    angles = np.zeros((len(t),3))
    if case=='combined':
        x = pulse*[.006,.004,-.003]
        x[:,1] *= np.cos(np.pi*u)*2
        angles = pulse*[.012,-.028,.008]
    else:
        x = pulse*([.008,0,0] if case=='lateral' else [0,.008,0])
    return p3.prev.extract(x,Rotation.from_rotvec(angles).as_quat(),hz)


def center(m,side=0):
    ids = m.ids[side]
    return ids[np.argmin(np.linalg.norm(m.bind[ids]-(m.centers[side]+[0,0,-.03]),axis=1))]


def envelope(d,hz):
    amplitude = np.linalg.norm(d,axis=1)*1000
    peak = float(amplitude.max())
    if peak<1e-8:
        return dict(peak_mm=0.,settle_s=None)
    above = np.flatnonzero(amplitude>.05*peak)
    last = (int(above[-1])+1)/hz
    settle = max(0.,last-STOP) if last <= len(d)/hz-.25 else None
    return dict(peak_mm=peak,settle_s=settle)


def reference(job):
    root,case,hz = job
    m = p3.prev.Fixture()
    p,r = stimulus(case,hz)
    field = p3.transfer(m,*p3.controls(p,r,hz,1.5,1.),'compact')
    g = p3.Coupled().integrate(m,field,hz)
    np.savez(root/f'{case}-{hz}.npz',general=g,field=field)
    print(case,hz,envelope(g[:,center(m)],hz),np.max(p3.strain(m,m.bind+g)),flush=True)


def assess(root):
    """Is stronger regional weighting alone compatible with invariant General?"""
    m = p3.prev.Fixture()
    cache = np.load(root/'combined-60.npz')
    g = cache['general']
    trial = dict(p3.CONFIG,front_mass_ratio=6.,front_compliance_ratio=9.,
                 damping_ratio=.35,shear_N_m=.45)
    changed = p3.Coupled(trial).integrate(m,cache['field'],60)
    diff = changed-g
    ids = m.ids[0]
    mid = ids[m.depth[ids]==.5]
    result = dict(trial=trial,reference=envelope(g[:,center(m)],60),
                  replacement=envelope(changed[:,center(m)],60),
                  mid_change_mm=np.linalg.norm(diff[:,mid],axis=2).max()*1000,
                  centroid_change_mm=np.linalg.norm(diff[:,ids].mean(1),axis=1).max()*1000)
    print(result)
    p3.dump(root/'assessment.json',result)


if __name__=='__main__':
    root = Path(sys.argv[1])
    with ProcessPoolExecutor(4) as pool:
        list(pool.map(reference,[(root,c,h) for c in CASES for h in RATES]))
    assess(root)
