"""Optional post-skin preview for open, layered surfaces with closed volume proxies.

Use evaluated coordinates in a rigid carrier frame and a fixed topology.
All layers share the spatial field. Check collisions externally on the full
evaluated mesh before accepting the result. Does not change the Basis solver.
"""
import numpy as np
from scipy.ndimage import gaussian_filter1d, minimum_filter1d

from elastic3d import _array, _level, _mesh, _points, _settings, volume


def _indices(faces, n):
    t = np.asarray(faces)
    if (t.ndim != 2 or t.shape[1] != 3 or t.dtype.kind not in 'iu'
            or not len(t) or t.min() < 0 or t.max() >= n):
        raise ValueError('expected indexed triangles')
    return t


def layered_delta(local, faces, proxies, freedom, centers, offsets, config):
    """Return local additive deltas (frames, vertices, 3) for a preview.

    proxies contains one closed oriented triangle list per driver, indexing
    the same vertices. freedom is a vertex mask from 0 (locked) to 1 (free).
    offsets is the result of elastic3d.simulate on primary animation only.
    """
    settings = _settings(config)
    if len(settings['planes']):
        raise ValueError('layered preview needs separate collision QC')
    x = _array(local, 'local')
    c = _points(centers, 'centers')
    shift = _array(offsets, 'offsets')
    gate = _array(freedom, 'freedom')
    if x.ndim != 3 or not len(x) or x.shape[2] != 3 or shift.shape != (len(x), *c.shape):
        raise ValueError('inconsistent frame or driver count')
    if gate.shape != (x.shape[1],) or np.any((gate < 0) | (gate > 1)):
        raise ValueError('expected one freedom in [0, 1] per vertex')
    if len(proxies) != len(c):
        raise ValueError('one closed proxy per driver')
    t = _indices(faces, x.shape[1])
    shells = []
    for proxy in proxies:
        h = _indices(proxy, x.shape[1])
        vertices, indices = np.unique(h, return_inverse=True)
        _mesh(x[0, vertices], indices.reshape(-1, 3))
        shells.append(h)
    edges = np.unique(np.sort(t[:, [[0,1], [1,2], [2,0]]].reshape(-1, 2)), axis=0)
    def lengths(y):
        return np.linalg.norm(y[:, edges[:, 0]] - y[:, edges[:, 1]], axis=-1)

    def normals(y):
        a, b, d = (y[:, i] for i in t.T)
        return np.cross(b-a, d-a)

    def volumes(y):
        return np.stack([volume(y-center, hull) for center, hull in zip(c, shells)], axis=1)

    ref = lengths(x)
    target = volumes(x)
    if np.any(ref <= 0) or np.any(target*target[0] <= 0):
        raise ValueError('degenerate edges or unstable reference volume')
    distance = np.linalg.norm(x[:, :, None]-c, axis=-1)
    weights = np.maximum(0, 1-(distance/settings['radius'])**2)**settings['falloff']
    total = weights.sum(axis=2, keepdims=True)
    if config.get('elastic_flexibility', 3) > 3:
        weights *= (1-np.prod(1-weights, axis=2, keepdims=True))/np.maximum(total, 1e-14)
    else:
        weights /= np.maximum(1, total)
    resistance = _level(config).get('pin_resistance', 1.)
    weights *= (gate/(gate+resistance*(1-gate)))[None, :, None]
    if np.any(weights.max(axis=1) == 0):
        raise ValueError('inactive driver')
    radial = np.array([(x-center)*weights[:, :, j, None] for j, center in enumerate(c)])

    def project(delta):
        # Each mode can change the volume of other proxies. Solve jointly.
        for _ in range(3):
            current = volumes(x+delta)
            jac = np.stack([(volumes(x+delta+.0001*mode)-current)*10000
                            for mode in radial], axis=2)
            try:
                update = np.linalg.solve(jac, (target-current)[:, :, None])[:, :, 0]
            except np.linalg.LinAlgError as exc:
                raise ValueError('dependent proxy controls') from exc
            delta = delta + np.einsum('ik,kijm->ijm', update, radial)
        return delta

    delta = project(weights @ shift)
    for _ in range(6):
        strain = abs(lengths(x+delta)/ref-1).max(1)
        travel = np.linalg.norm(delta, axis=-1).max(1)
        if strain.max() <= settings['max_strain'] and travel.max() <= settings['max_displacement']:
            break
        factor = np.minimum(1, settings['max_strain']*.97/np.maximum(strain, 1e-10))
        factor = np.minimum(factor, settings['max_displacement']/np.maximum(travel, 1e-10))
        # Spread peak limiting to nearby frames without retiming the input.
        factor = np.minimum(factor, gaussian_filter1d(minimum_filter1d(factor, 3), .85))
        delta = project(delta*factor[:, None, None])
    else:
        raise ValueError('strain or displacement limit exceeded')
    if (not np.isfinite(delta).all() or np.any(delta[:, gate == 0] != 0)
            or np.any((normals(x+delta)*normals(x)).sum(-1) <= 0)
            or np.max(abs(volumes(x+delta)/target-1)) > settings['volume_tolerance']):
        raise ValueError('unsafe candidate, keep the source animation')
    return delta
