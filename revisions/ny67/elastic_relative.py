"""Opt-in local relative_v1 volume calibration and DEV-02.1 transport.

Positions are carrier-local, right/up/back. A single continuous spatial
field drives fitted layers. Callers audit contacts on the full posed mesh.
"""
import json
import numpy as np
from scipy.spatial import ConvexHull
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path

_spec = spec_from_file_location('_studio_dev02', Path(__file__).resolve().parents[1]/'universal/elastic3d.py')
_dev02 = module_from_spec(_spec)
_spec.loader.exec_module(_dev02)
_settings, _level = _dev02._settings, _dev02._level
simulate, volume = _dev02.simulate, _dev02.volume


_size = json.loads((Path(__file__).resolve().parents[1] /
                    'universal/relative_v1.json').read_text())


def volume_ratio(size, shape, version='relative_v1'):
    """Owner-defined local volume. The contour-preserving solver supports Shape 5."""
    if (version != _size['version'] or type(shape) is not int or shape != 5
            or type(size) is not int or str(size) not in _size['target_volume_ratio']):
        raise ValueError('unsupported relative size/shape calibration')
    return _size['target_volume_ratio'][str(size)]


def hull(points, indices):
    """Fixed connectivity for local volume comparisons, even in motion."""
    ids = np.asarray(indices)
    mesh = ConvexHull(points[ids])
    tri = ids[mesh.simplices]
    a, b, c = points[tri].transpose(1, 0, 2)
    reverse = (np.cross(b-a, c-a)*mesh.equations[:, :3]).sum(1) < 0
    tri[reverse] = tri[reverse, ::-1]
    return tri


def smooth(t):
    s = np.clip(t, 0., 1.)
    return s*s*(3.-2.*s)


def layer_profile(points, center, extent, taper, depth_start, depth_width, delay):
    """Return shared smooth support and lag over neighboring material layers.

    Positive depth goes toward the front of the model (-Z). Coordinates
    are absolute bind positions. Exclude unrelated layers before use.
    """
    if (not 0 < taper <= 1 or not 0 <= delay <= 1 or depth_width <= 0
            or np.any(np.asarray(extent) <= 0)):
        raise ValueError('invalid support or depth')
    distance = np.sum(((points-center)/extent)**4, axis=-1)**.25
    return smooth((1-distance)/taper), delay*smooth((-points[..., 2]-depth_start)/depth_width)


def vertical(y, radius, level):
    """Use the historical lift response directly, without a second driver.

    Level 3 yields unit small-signal DEV gain. One normalized lift unit
    corresponds to 10 percent of the local radius on this calibration.
    """
    if level not in (3, 4) or radius <= 0:
        raise ValueError('uncalibrated lift')
    unit = radius*.10
    x = y/(2*unit)*(level-1)
    z = np.maximum(np.abs(x)-1, 0)
    return unit*np.sign(x)*(np.minimum(1, np.abs(x))+z/(1+(z/1.52)**4)**.25)


def _volumes(x, centers, shells):
    return np.stack([volume(x-center, t) for t, center in zip(shells, centers)], axis=1)


def _correct(x, target, centers, shells, modes, delta):
    """Simultaneous Newton correction in overlapping bilateral modes."""
    for _ in range(5):
        y = x+delta
        v = _volumes(y, centers, shells)
        if np.max(abs(v/target-1)) < 1.e-8:
            return delta
        jac = np.stack([(_volumes(y+.0001*m, centers, shells)-v)*10000 for m in modes], axis=2)
        inc = np.linalg.solve(jac, (target-v)[..., None])[..., 0]
        delta = delta + np.einsum('fk,kfij->fij', inc, modes)
    raise ValueError('local volume correction did not converge')


def relative_motion(x, positions, rotations, centers, shells, freedom,
                    lag, config, *, size, shape, bounce, fps):
    """x is (frames, points, 3) in carrier space, relative to positions.
    centers are ordered left-to-right by increasing x. Lag is in frames.
    Returns separate local size and secondary deltas for QC.
    """
    x, centers = np.asarray(x, float), np.asarray(centers, float)
    gate, lag = np.asarray(freedom), np.asarray(lag)
    ratio = volume_ratio(size, shape)
    settings = _settings(config)
    radius = config['reference_radius']
    if (len(shells) != 2 or centers.shape != (2, 3) or centers[0, 0] >= centers[1, 0]
            or gate.shape != (x.shape[1],) or lag.shape != gate.shape
            or np.any((gate < 0) | (gate > 1) | (lag < 0) | (lag > 1))
            or len(settings['planes'])):
        raise ValueError('invalid bilateral inputs')
    # Shape 5 uses an isotropic expansion about the regional centroid
    # before feathering into the anchored border.
    mid = centers.mean(axis=0)
    half = smooth(.5+(x[..., 0]-mid[0])/(1.4*radius))
    expand = (x-mid)*gate[None, :, None]
    modes = [expand*(1-half[..., None]), expand*half[..., None]]
    target = ratio*_volumes(x, centers, shells)
    if not np.all(target > 0):
        raise ValueError('invalid volume proxy')
    scale = _correct(x, target, centers, shells, modes, (ratio**(1/3)-1)*expand)
    sized = x+scale
    q = simulate(positions, rotations, 1/fps, centers, config)
    q[..., 1] = vertical(q[..., 1], radius, bounce)
    # One driver per side, same response law as layered_delta. The deeper
    # layer leads the free surface by a fractional sample.
    resistance = _level(config)['pin_resistance']
    d = np.linalg.norm(sized[:, :, None]-centers, axis=-1)
    w = np.maximum(0, 1-(d/settings['radius'])**2)**settings['falloff']
    w *= ((1-np.prod(1-w, axis=2))/np.maximum(w.sum(axis=2), 1e-14))[..., None]
    w *= (gate/(gate+resistance*(1-gate)))[None, :, None]
    drive = (w @ q)*(1-lag[None, :, None]) + (w @ q[np.maximum(np.arange(len(q))-1, 0)])*lag[None, :, None]
    radial = [(sized-c)*w[:, :, k, None] for k, c in enumerate(centers)]
    secondary = _correct(sized, target, centers, shells, radial, drive)
    if (not np.isfinite(secondary).all() or np.any((scale+secondary)[:, gate == 0])
            or np.linalg.norm(secondary, axis=-1).max() > settings['max_displacement']):
        raise ValueError('unsafe response')
    return scale, secondary
