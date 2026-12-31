"""PHY-02. SI, carrier right/up/back. Only synthetic fixtures."""
from pathlib import Path
import json
import sys
from typing import Protocol

import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial.distance import cdist
from scipy.spatial import ConvexHull

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'r4'))
import elastic20 as old

CFG = json.loads((HERE/'config.json').read_text())
BASIS = np.diag([-1., 1., -1.])  # NatuPy left/up/forward


def poses(case, hz):
    """Sample analytic input independently of output FPS. Loops have a warm lead and tail."""
    if case not in CFG['cases'] or hz not in CFG['hz']:
        raise ValueError('unknown motion or clock')
    count = CFG['seconds'] * hz
    start = count*3 if case == 'loop' else 0
    t = np.arange(-start, count + (count if start else 0))/hz
    u = np.clip((t-.25)/1.25, 0, 1)
    pulse = np.sin(np.pi*u)**4
    wave = np.sin(4*np.pi*t)
    x = np.zeros((len(t), 3))
    angles = np.zeros_like(x)
    if case in ('lateral', 'vertical', 'depth'):
        x[:, ('lateral','vertical','depth').index(case)] = pulse
    elif case == 'turn_stop':
        a = np.clip((t-.3)/.6, 0, 1)
        angles[:, 1] = a*a*(2-a)  # nonzero incoming velocity at the stop
    elif case == 'combined':
        x = pulse[:, None]*np.stack([np.cos(6*t), wave*.42, np.sin(8*t)], 1)
        angles[:, 1] = pulse*np.sin(5*t)
        angles[:, 2] = pulse*.28
    elif case in ('periodic','loop'):
        x[:, 1] = .45*wave*(pulse if case == 'periodic' else 1.)
    quat = Rotation.from_rotvec(angles*CFG['turn_rad']).as_quat()
    return x*CFG['stroke_m'], quat, slice(start, start+count)


def extract(position, quat, hz):
    """Quaternion sign invariant. Reject cuts, restart each continuous segment independently."""
    p, q = np.asarray(position, float), np.asarray(quat, float)
    if (hz not in CFG['hz'] or len(p)<3 or p.shape != (len(p),3) or q.shape != (len(p),4)
            or not np.isfinite(p).all() or not np.isfinite(q).all()):
        raise ValueError('bad samples')
    r = Rotation.from_quat(q)
    if (np.linalg.norm(np.diff(p, axis=0), axis=1).max() > .05
            or (r[:-1].inv()*r[1:]).magnitude().max() > .5):
        raise ValueError('split at cut and restart')
    return p, r.as_matrix()


def drive(p, r, hz):
    from natupy import drive_from_poses
    return np.array(drive_from_poses(p@BASIS, BASIS@r@BASIS, hz))


class Fixture:
    """Two solid rounded cubic grids, closed surface and fixed center tetrahedral fan."""
    def __init__(self):
        grid = np.indices((5,5,5)).reshape(3,-1).T/2-1
        grid = grid[np.abs(grid).max(1)==1]
        g = grid/np.linalg.norm(grid, ord=5, axis=1)[:,None]
        g *= (.047,.047,.031)
        g *= np.cbrt(CFG['volume_ml']*1e-6/ConvexHull(g).volume)
        self.centers = np.array([[-.078,.018,-.079],[.078,.018,-.079]])
        self.bind = np.vstack([g+c for c in self.centers])
        self.ids = np.split(np.arange(len(self.bind)),2)
        self.shells = [old.ref.hull(self.bind,i) for i in self.ids]
        self.tri = np.vstack(self.shells)
        self.edges = np.unique(np.sort(np.vstack([self.tri[:,[i,i-1]] for i in range(3)])),axis=0)
        self.depth = np.tile(.5-.5*g[:,2]/abs(g[:,2]).max(),2)
        self.gate = old.ref.smooth((self.depth-.08)/.9)
        self.floor = self.bind[:,1].min()-CFG['clearance_m']


class Backend(Protocol):
    def solve(self, mesh: Fixture, p: np.ndarray, r: np.ndarray, hz: int) -> np.ndarray:
        """Return frame × vertex × xyz local offsets in m."""


class Legacy:
    def solve(self, m, p, r, hz):
        x = np.broadcast_to(m.bind,(len(p),*m.bind.shape))
        cfg = dict(elastic_flexibility=CFG['legacy_level'], reference_radius=CFG['radius_m'])
        return old.solve(x,m.bind,p,r,m.centers,m.shells,m.centers,m.gate,m.depth,
                         cfg,ratio=1.,fps=hz,shape=5,bounce=None)[1]


def weights(vertices, controls):
    """Partition of unity over nearby rest samples. No phase or force added."""
    d = cdist(vertices, controls)
    w = np.exp(-.5*(d/.023)**2)
    return w/w.sum(1,keepdims=True)


class Reduced:
    def solve(self, m, p, r, hz):
        from natupy import SwayModel
        inputs = drive(p,r,hz)
        out = np.zeros((len(p),*m.bind.shape))
        for side, ids in zip(('L','R'),m.ids):
            model = SwayModel(CFG['volume_ml'],CFG['condition'],adult=True,side=side,
                              softness=CFG['softness'], damping=CFG['damping'])
            keys = list(model.rest)
            controls = np.array([model.rest[k] for k in keys])@BASIS
            w = weights(m.bind[ids],controls)
            for f, sample in enumerate(inputs):
                delta = model.step(1/hz,sample)
                out[f,ids] = w @ (np.array([delta[k] for k in keys])@BASIS)
        return out*m.gate[None,:,None]


def bake(delta,hz,window):
    if hz not in CFG['hz'] or not np.isfinite(delta).all():
        raise ValueError('invalid bake')
    return delta[window][::hz//CFG['fps']].copy()
