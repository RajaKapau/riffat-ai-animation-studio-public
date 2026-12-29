"""Numerical DEV-02.1 gates only. No preview or character assets."""
import json
import sys
from pathlib import Path

import numpy as np

from elastic3d import LEVELS, simulate, deform
from motion_fixture import FPS, STOP, CENTERS, metrics, motions, norm, sphere


def measure(v, t, edges, name, p, r, level):
    config = {'elastic_flexibility': level}
    control = simulate(p, r, 1/FPS, CENTERS, config)
    mesh = deform(v, t, CENTERS, control, config)
    end = {'abrupt_stop': 22, 'reversal': 42}.get(name, STOP)
    data = metrics(v, t, edges, mesh, 0., end)
    del data['seconds']
    # Extra fold check specific to this star-shaped fixture, about its origin.
    a, b, c = np.moveaxis(mesh[:, t], 2, 0)
    oriented = np.einsum('fti,fti->ft', a, np.cross(b-a, c-a))
    data['radial_flips'] = int(np.count_nonzero(oriented <= 0))
    data['rms'] = float(np.sqrt(np.mean(norm(mesh[:end]-v)**2)))
    data['axis_peak'] = np.abs(control).max((0, 1)).tolist()
    limits = LEVELS[str(level)]
    data['limit_hits'] = int((norm(control) >= limits['travel']-1e-9).sum())
    if not (np.isfinite(mesh).all() and data['inverted'] == data['radial_flips'] == 0
            and data['strain'] <= limits['strain'] + 1e-9
            and data['peak'] <= limits['travel'] + 1e-9 and data['drift'] <= .001
            and data['final'] < .001 and data['max_step'] < .30):
        raise ValueError((level, name, data))
    if name == 'combined':
        if min(data['axis_peak']) <= 0 or not 0 < data['affected_fraction'] < 1:
            raise ValueError('Expected local multiaxial deformation')
        if level == 3:
            old = {'translation': .28, 'rotation': .23}
            legacy = simulate(p, r, 1/FPS, CENTERS, old)
            np.testing.assert_array_equal(control, legacy)
            np.testing.assert_array_equal(mesh, deform(v, t, CENTERS, legacy, old))
        if level >= 7:
            # Determinism, followed by a separate forced-contact case.
            np.testing.assert_array_equal(control, simulate(p, r, 1/FPS, CENTERS, config))
            np.testing.assert_array_equal(mesh, deform(v, t, CENTERS, control, config))
            ceiling = 1.01
            if mesh[:, :, 1].min() >= -ceiling:
                raise ValueError('Contact fixture missed plane')
            blocked = deform(v, t, CENTERS, control, dict(config, planes=[[0, 1, 0, -ceiling]]))
            data['plane_penetration'] = max(0., float(-ceiling-blocked[:, :, 1].min()))
            if data['plane_penetration'] > 1e-9:
                raise ValueError('Plane constraint violated')
    if name == 'abrupt_stop':
        x = control[:, 0, 0]
        data['lag_frames'] = int(x[end:].argmax())
        if x[:end].min() >= 0 or x[end:].max() <= 0 or not 0 < data['lag_frames'] < FPS:
            raise ValueError('No braking response')
    return data


def run():
    v, t = sphere()
    edges = np.unique(np.sort(t[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)), axis=0)
    result = {}
    for name, p, r in motions():
        levels = range(1, 11) if name == 'combined' else range(7, 11)
        data = {str(i): measure(v, t, edges, name, p, r, i) for i in levels}
        if name != 'idle':
            rms = np.array([row['rms'] for row in data.values()])
            if np.any(rms[1:] <= 1.05*rms[:-1]):
                raise ValueError(('Insufficient separation', name, rms))
        elif any(row['peak'] for row in data.values()):
            raise ValueError('Unforced motion')
        result[name] = data
        print(name, [round(row['rms'], 5) for row in data.values()], flush=True)
    return result


if __name__ == '__main__':
    results = run()
    with Path(sys.argv[1]).open('x') as f:
        json.dump(results, f, allow_nan=False, indent=2)
        f.write('\n')
