"""Opt-in, offline carrier-local secondary motion for a closed control surface.

Use seconds and one length unit throughout. Pass only the primary carrier
motion, never a track already containing bounce. Revert to the original
pipeline if validation raises ValueError. No mutations of rig or rest data.
"""
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import connected_components


HERE = Path(__file__).resolve().parent
PRESET = json.loads((HERE / 'elastic.json').read_text())
LEVELS = json.loads((HERE / 'flexibility.json').read_text())


def _level(config):
    # Missing key means legacy raw parameters, including the historical A preset.
    if 'elastic_flexibility' not in config:
        return {}
    level = config['elastic_flexibility']
    if type(level) is not int or not 1 <= level <= 10:
        raise ValueError('elastic_flexibility must be an integer from 1 to 10')
    return LEVELS[str(level)]


def _load_volume():
    # Reuse D2 signed volume without importing other revisions' local modules.
    spec = spec_from_file_location('_d2_soft', HERE.parent / 'bentham/r54d2/soft.py')
    module = module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.volume


volume = _load_volume()


def _array(value, name):
    a = np.asarray(value, dtype=float)
    if not np.isfinite(a).all():
        raise ValueError(f'non-finite {name}')
    return a


def _points(data, name):
    a = _array(data, name)
    if a.ndim != 2 or a.shape[1] != 3 or not len(a):
        raise ValueError(f'expected {name} (N,3)')
    return a


def _settings(config):
    unknown = set(config).difference(PRESET, ('elastic_flexibility', 'reference_radius'))
    if unknown:
        raise ValueError(f'unknown parameters {unknown}')
    # Absolute overrides remain hard constraints for a specific character.
    scale = config.get('reference_radius', 1.)
    if type(scale) not in (float, int) or not np.isfinite(scale) or scale <= 0:
        raise ValueError('reference_radius must be positive')
    row = _level(config)
    c = PRESET.copy()
    if row:
        c.update(translation=row['translation'], rotation=row['rotation'],
                 stiffness=np.multiply(PRESET['stiffness'], row['spring']),
                 damping=np.multiply(PRESET['damping'], row['damper']),
                 radius=PRESET['radius'] * row['support'],
                 max_displacement=row['travel'], max_strain=row['strain'])
    c['radius'] *= scale
    c['max_displacement'] *= scale
    c.update(config)
    for k in ('stiffness', 'damping'):
        c[k] = _array(c[k], k)
        if c[k].shape != (3,) or min(c[k]) <= 0:
            raise ValueError(f'{k} must have three positive components')
    for k in ('translation', 'rotation', 'mass', 'coupling', 'radius', 'falloff',
              'max_displacement', 'max_strain', 'volume_tolerance'):
        if type(c[k]) not in (float, int) or not np.isfinite(c[k]):
            raise ValueError(k)
    if min(c['translation'], c['rotation']) < 0 or c['falloff'] < 2:
        raise ValueError('use nonnegative inertial gains and falloff >= 2')
    if not (-0.5 < c['coupling'] < 1):
        raise ValueError('stiffness must be positive definite')
    if (min(c['mass'], c['radius'], c['max_displacement']) <= 0
            or not 0 < c['max_strain'] < 1 or not 0 < c['volume_tolerance'] < 1):
        raise ValueError('expected positive scales and fractional tolerances')
    if type(c['substeps']) is not int or not 1 <= c['substeps'] <= 128:
        raise ValueError('invalid substeps')
    return c


def simulate(positions, rotations, dt, centers, config):
    """Return (frames, drivers, 3) offsets. Rotations map local to world.

    D4 acceleration split extended to batched rigid point velocities. Linear
    endpoint continuation, light offline filtering, implicit Euler like D2
    with a coupled stiffness matrix and a unilateral displacement stop.
    """
    p = _points(positions, 'positions')
    r = _array(rotations, 'rotations')
    centers = _points(centers, 'centers')
    c = _settings(config)
    if not np.isfinite(dt) or dt <= 0 or len(p) < 3:
        raise ValueError('need three frames or more at a positive timestep')
    if (r.shape != (len(p), 3, 3) or not np.allclose(r.transpose(0, 2, 1) @ r, np.eye(3), atol=1e-5)
            or np.any(np.linalg.det(r) < 0)):
        raise ValueError('expected proper rotation matrices without scale or shear')

    # Second difference of R(t) * center includes both tangential and
    # centripetal terms. Translation does not depend on the lever arm.
    velocity = np.diff(p, axis=0)[:, None] / dt
    lever_velocity = np.diff(r, axis=0) @ centers.T / dt
    combined = c['translation'] * velocity + c['rotation'] * lever_velocity.transpose(0, 2, 1)
    accel = np.zeros((len(p), len(centers), 3))
    accel[1:-1] = np.diff(combined, axis=0) / dt
    load = -gaussian_filter1d(accel, 1 / (45 * dt), axis=0, mode='constant') @ r

    k = c['stiffness'] / c['mass']
    stiffness = c['coupling'] * np.sqrt(np.outer(k, k))
    np.fill_diagonal(stiffness, k)
    steps = c['substeps']
    h = dt / steps
    implicit = np.linalg.inv(np.diag(1 + h * c['damping'] / c['mass']) + h*h * stiffness)
    x = np.zeros_like(load[0])
    v = np.zeros_like(x)
    offsets = np.zeros_like(load)
    limit = c['max_displacement']
    for frame in range(1, len(load)):
        a, b = load[frame-1:frame+1]
        for j in range(1, steps+1):
            force = a + (b-a) * (j/steps)
            v = (v + h * (force - x @ stiffness)) @ implicit
            x += h * v
            # Unilateral stop. Kill only outward velocity to avoid windup.
            distance = np.linalg.norm(x, axis=1)
            hit = distance > limit
            if hit.any():
                n = x[hit] / distance[hit, None]
                x[hit] = limit * n
                v[hit] -= np.maximum(0, (v[hit]*n).sum(1, keepdims=True)) * n
        offsets[frame] = x
    return _array(offsets, 'simulation')


def _normals(x, faces):
    a, b, c = x[faces.T]
    return np.cross(b-a, c-a)


def _mesh(x, faces):
    t = np.asarray(faces)
    if (t.ndim != 2 or t.shape[1] != 3 or not len(t) or t.dtype.kind not in 'iu'
            or t.min() < 0 or t.max() >= len(x)):
        raise ValueError('invalid triangular topology')
    edge = np.stack((t, np.roll(t, -1, axis=1)), axis=-1).reshape(-1, 2)
    edges, counts = np.unique(np.sort(edge, axis=1), axis=0, return_counts=True)
    if (np.any(counts != 2) or len(np.unique(edge, axis=0)) != len(edge)
            or len(np.unique(t)) != len(x)):
        raise ValueError('use a closed, consistently wound shell without loose vertices')
    graph = csr_matrix((np.ones(len(edges)), tuple(edges.T)), shape=(len(x), len(x)))
    if connected_components(graph, directed=False, return_labels=False) != 1:
        raise ValueError('solve disconnected shells separately for independent volumes')
    normals = _normals(x, t)
    if np.any(np.linalg.norm(normals, axis=1) == 0):
        raise ValueError('degenerate triangle')
    return t, edges.T, normals


def deform(vertices, faces, centers, offsets, config, *, anchors=None):
    """Return (F,N,3) absolute positions. Planes [nx,ny,nz,d] keep n·x >= d.

    Optional anchors hold the mesh locally (0 free, 1 fixed).
    Compact support, signed-volume projection and conservative line search
    limit the additional local motion. Does not detect self-intersections.
    """
    x = _points(vertices, 'vertices')
    centers = _points(centers, 'centers')
    offsets = _array(offsets, 'offsets')
    if offsets.ndim != 3 or offsets.shape[1:] != centers.shape or not len(offsets):
        raise ValueError('offsets must match centers')
    c = _settings(config)
    t, (i, j), normal = _mesh(x, faces)
    rest = np.linalg.norm(x[i]-x[j], axis=1)
    origin = x.mean(0)
    target = volume(x-origin, t)
    if abs(target) <= np.finfo(float).eps * np.ptp(x, axis=0).max()**3:
        raise ValueError('vanishing signed volume')

    planes = _array(c['planes'], 'planes')
    if planes.size:
        if planes.ndim != 2 or planes.shape[1] != 4 or not np.allclose(
                np.linalg.norm(planes[:, :3], axis=1), 1):
            raise ValueError('use plane [unit normal, distance]')
        clearance = x @ planes[:, :3].T - planes[:, 3]
        if clearance.min() < 0:
            raise ValueError('rest shell already intersects collision plane')

    d = np.linalg.norm(x[:, None]-centers, axis=2) / c['radius']
    weights = np.maximum(0, 1-d*d)**c['falloff']
    if np.any(weights.max(0) == 0):
        raise ValueError('control has no vertex in range')
    total = weights.sum(1, keepdims=True)
    if config.get('elastic_flexibility', 3) > 3:
        # Smooth union instead of a crease where neighboring supports overlap.
        coverage = 1 - np.prod(1 - weights, axis=1, keepdims=True)
        weights *= coverage / np.maximum(total, np.finfo(float).tiny)
    else:
        weights /= np.maximum(1, total)
    if anchors is not None:
        pin = _array(anchors, 'anchors')
        if pin.shape != (len(x),) or np.any((pin < 0) | (pin > 1)):
            raise ValueError('one anchor strength in [0,1] per vertex')
        resistance = _level(config).get('pin_resistance', 1.)
        weights *= ((1 - pin) / (1 + (resistance - 1) * pin))[:, None]
        if np.any(weights.max(0) == 0):
            raise ValueError('control fully pinned')
    # D3's radial volume solve generalized to a compact, area-normal
    # correction. The ring leaves the peak driver and support boundary alone.
    vertex_normal = np.zeros_like(x)
    for column in t.T:
        np.add.at(vertex_normal, column, normal)
    gate = weights.sum(1, keepdims=True)
    direction = vertex_normal / np.maximum(np.linalg.norm(vertex_normal, axis=1, keepdims=True),
                                            np.finfo(float).tiny)
    ring = direction * gate * (1-gate)
    rate = np.sum(ring * vertex_normal) / 6
    tolerance = abs(target) * c['volume_tolerance']
    result = np.empty((len(offsets), *x.shape))
    for frame, shift in enumerate(offsets):
        delta = weights @ shift
        if rate > 0:
            for _ in range(3):
                error = target - volume(x-origin+delta, t)
                if abs(error) <= tolerance * 0.01:
                    break
                delta += ring * (error/rate)

        scale = c['max_displacement'] / max(c['max_displacement'], np.linalg.norm(delta, axis=1).max())
        if planes.size:
            inward = -delta @ planes[:, :3].T
            mask = inward > 0
            if mask.any():
                scale = min(scale, np.min(clearance[mask]/inward[mask]))
        for _ in range(20):
            y = x + scale * delta
            strain = np.max(np.abs(np.linalg.norm(y[i]-y[j], axis=1)/rest - 1))
            if strain > c['max_strain']:
                scale *= 0.99 * c['max_strain']/strain
            elif (np.any((_normals(y, t)*normal).sum(1) <= 0)
                  or abs(volume(y-origin, t)-target) > tolerance):
                scale *= 0.5
            else:
                result[frame] = y
                break
        else:
            raise ValueError(f'no safe correction at sample {frame}, keep prior bake')
    return result
