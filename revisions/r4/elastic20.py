"""Opt-in extension of the paired distributed_v2 field in carrier space.

Stiffness softens by axis while damping tracks its square root. The pin mask
is invariant. New support weights blend in rest space after static fitting.
Each layer relaxes separately under the coupled, motion-driven load.
"""
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
PROFILE = json.loads((HERE/'elastic20.json').read_text())
_spec = spec_from_file_location('_distributed', HERE/PROFILE['legacy_solver'])
base = module_from_spec(_spec)
_spec.loader.exec_module(base)
ref = base.ref


def parameters(level):
    """Dispatch 1–10 without changing presets. Endpoints are dimensionless."""
    if type(level) is not int or not 1 <= level <= 20:
        raise ValueError('elastic_flexibility must be an integer from 1 to 20')
    t = max(0., (level-10)/10)
    scale = 1 + t*(np.array(PROFILE['stiffness_fraction_at_20'])-1)
    control = base.PROFILE['torso']
    transfer = {k: v+t*(PROFILE['transfer_at_20'][k]-v) for k, v in control.items()}
    return dict(driver_level=min(level, 10), stiffness=scale.tolist(),
                damping=np.sqrt(scale).tolist(), transfer=transfer,
                fit_mix=t*PROFILE['fitted_weight_mix_at_20'])


def solve(x, bind, positions, rotations, centers, shells, drivers, gate, layer,
          config, *, ratio, fps, shape=5, region='torso', elastic=True, bounce=4):
    """Return local size, dynamic displacement and driver traces.

    Check topology and contacts on the posed mesh independently. Hard
    overrides for stiffness, damping and travel retain precedence.
    """
    level = config['elastic_flexibility']
    controls = parameters(level)
    if level <= 10:
        return base.solve(x, bind, positions, rotations, centers, shells, drivers,
                          gate, layer, config, ratio=ratio, fps=fps, shape=shape,
                          region=region, elastic=elastic, bounce=bounce)
    x, bind, centers, drivers, gate, layer = (
        np.asarray(a, float) for a in (x, bind, centers, drivers, gate, layer))
    if (region != 'torso' or not elastic or fps <= 0
            or x.shape != (len(positions), len(bind), 3) or layer.shape != gate.shape
            or any(not np.isfinite(a).all() for a in [x, bind, centers, gate, layer])):
        raise ValueError('unsupported region or invalid calibration')
    cfg = dict(config, elastic_flexibility=controls['driver_level'])
    c = ref._settings(cfg)
    if len(c['planes']):
        raise ValueError('use external collision checks')
    for key in ('stiffness', 'damping'):
        cfg.setdefault(key, c[key]*controls[key])
    radius = cfg['reference_radius']
    args = bind, centers, shells, gate, radius, ratio, shape
    size, side, target = base.contour(x, *args)
    rest_fit = base.contour(bind[None], *args)[0][0]
    support = bind + controls['fit_mix']*rest_fit
    w = base.legacy.stencil_weights(support, drivers, gate, cfg)
    edge = base.PROFILE['propagation']
    w *= (1 + edge['edge_weight']*(1-w.sum(1))**edge['power'])[:, None]
    if np.any(w.max(axis=0) <= 0):
        raise ValueError('uncovered driver')
    q = ref.simulate(positions, rotations, 1/fps, drivers, cfg)
    if bounce is not None:
        q[..., 1] = ref.vertical(q[..., 1], radius, bounce)
    center = centers[0] + side[:, None]*(centers[1]-centers[0])
    relative = np.tanh((support-center)/radius)
    drive = base.transfer(w @ q, layer, relative, controls['transfer'])
    sized = x + size
    modes = [(sized-c0)*(w.sum(1)*share)[:, None]
             for c0, share in zip(centers, (1-side, side))]
    dyn = ref._correct(sized, target, centers, shells, modes, drive)
    if (not np.isfinite(dyn).all() or np.any((size+dyn)[:, gate == 0])
            or np.linalg.norm(dyn, axis=-1).max() > c['max_displacement']):
        raise ValueError('unsafe response')
    return size, dyn, q
