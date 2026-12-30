"""Offline paired-surface dynamics in right, up, back carrier space.

The upstream DEV-02.1 level sets the driver, support and safety envelope.
This version changes the spatial response, without modifying legacy solvers.
"""
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
import json

import numpy as np


_here = Path(__file__).resolve().parent
_spec = spec_from_file_location('_r1_tissue', _here.parent / 'r1/tissue.py')
legacy = module_from_spec(_spec)
_spec.loader.exec_module(legacy)
ref = legacy.ref
PROFILE = json.loads((_here / 'elastic_response.json').read_text())


def contour(x, bind, centers, shells, gate, radius, ratio, shape):
    """Conserve each closed proxy volume after anchored shape redistribution."""
    if (shape not in (5, 6, 7) or min(radius, ratio) <= 0 or not np.isfinite([radius, ratio]).all()
            or centers.shape != (2, 3) or centers[0, 0] >= centers[1, 0]
            or len(shells) != 2 or x.shape[1:] != bind.shape
            or gate.shape != (len(bind),) or np.any((gate < 0) | (gate > 1))):
        raise ValueError('invalid calibration')
    mid = centers.mean(0)
    side = ref.smooth(.5 + (bind[:, 0]-mid[0])/(1.4*radius))
    start = ref._volumes(x, centers, shells)
    if np.any(start <= 0):
        raise ValueError('misoriented volume proxy')
    target = ratio*start
    expansion = (x-mid)*gate[:, None]
    modes = [expansion*(1-side[:, None]), expansion*side[:, None]]
    delta = (np.cbrt(ratio)-1)*expansion
    if shape > 5:
        c = PROFILE['shape7']
        height = (bind[:, 1]-mid[1])/radius
        forward = (mid[2]-bind[:, 2])/radius
        support = ref.smooth((forward-c['rear_in_radii'])/c['span_in_radii'])
        shift = np.tanh(height/c['height_transition_in_radii'])
        delta[..., 2] -= radius*c['amplitude_in_radii']*((shape-5)/2)*shift*support*gate
    return ref._correct(x, target, centers, shells, modes, delta), side, target


def transfer(direct, layer, relative, profile):
    """Diffuse inertial load through thickness and apply deviatoric shear.

    The causal relaxation of each depth has mean delay in source frames.
    S = d ⊗ n + n ⊗ d - 2 (d·n) I / 3, n = (0,0,-1). This trace-free
    mode stretches and compresses opposing directions as momentum changes.
    Exact finite volume is corrected on closed proxies after this step.
    """
    lag = profile['lag_frames']*layer[:, None]
    gain = profile['inner'] + (profile['outer']-profile['inner'])*layer[:, None]
    if (np.any(lag < 0) or np.any(gain < 0) or not np.isfinite([*profile.values()]).all()
            or np.any((layer < 0) | (layer > 1))):
        raise ValueError('invalid depth profile')
    result = direct*gain
    for i in range(1, len(result)):
        result[i] = (result[i] + lag*result[i-1])/(1+lag)
    shear = -result*relative[:, 2:3] + (2/3)*result[..., 2:]*relative
    shear[..., 2] -= (result*relative).sum(-1)
    return result + profile['shear']*shear


def solve(x, bind, positions, rotations, centers, shells, drivers, gate, layer,
          config, *, ratio, fps, shape=5, region='torso', elastic=True, bounce=4):
    """Pose with a primary motion only. Validate topology and contacts externally.

    Bounce-only control holds upstream driver and static fitting fixed, then
    projects the mean vertical stroke to a common pinned support. No lateral,
    depth, shear or lag input. Volume correction may introduce small cross terms.
    """
    x, bind, centers, drivers, gate, layer = (
        np.asarray(a, float) for a in (x, bind, centers, drivers, gate, layer))
    if (region not in ('torso', 'thigh') or fps <= 0 or x.shape != (len(positions), len(bind), 3)
            or layer.shape != gate.shape or not np.isfinite(layer).all()
            or any(not np.isfinite(a).all() for a in [x, bind, centers, gate])):
        raise ValueError('invalid regional geometry')
    c = ref._settings(config)
    if len(c['planes']):
        raise ValueError('use external collision checks')
    radius = config['reference_radius']
    size, side, target = contour(x, bind, centers, shells, gate, radius, ratio, shape)
    q = ref.simulate(positions, rotations, 1/fps, drivers, config)
    if bounce is not None:
        q[..., 1] = ref.vertical(q[..., 1], radius, bounce)
    w = legacy.stencil_weights(bind, drivers, gate, config)
    # Expose the weak annulus of each compact kernel without unpinning the
    # boundary or multiplying the core stroke. F(s) has positive derivative.
    if region == 'torso':
        s = w.sum(1)
        w *= (1 + PROFILE['propagation']['edge_weight']*(1-s)**PROFILE['propagation']['power'])[:, None]
    if np.any(w.max(axis=0) <= 0):
        raise ValueError('uncovered driver')
    if elastic:
        center = centers[0] + side[:, None]*(centers[1]-centers[0])
        relative = np.tanh((bind-center)/radius)
        drive = transfer(w @ q, layer, relative, PROFILE[region])
    else:
        drive = np.zeros_like(x)
        if bounce is not None:
            drive[..., 1] = q[..., 1].mean(1)[:, None]*w.sum(1)
    sized = x+size
    modes = [(sized-center)*(w.sum(1)*share)[:, None]
             for center, share in zip(centers, (1-side, side))]
    dyn = ref._correct(sized, target, centers, shells, modes, drive)
    if (not np.isfinite(dyn).all() or np.any((size+dyn)[:, gate == 0])
            or np.linalg.norm(dyn, axis=-1).max() > c['max_displacement']):
        raise ValueError('unsafe response')
    return size, dyn, q
