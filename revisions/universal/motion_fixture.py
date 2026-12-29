"""Reproducible scale-normalized comparison against the archived F solver."""
import json
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation

HERE = Path(__file__).resolve().parent
FPS = 30
CENTERS = np.array([[-.38, -.88, .18], [.38, -.88, .18]])
STOP = 90


def sphere(rows=24, cols=48):
    # Outward winding, shared poles and no duplicate UV seam vertices.
    vertices = [[0, 0, 1]]
    faces = []
    for j in range(1, rows):
        t = np.pi*j/rows
        for i in range(cols):
            p = 2*np.pi*i/cols
            vertices.append([np.sin(t)*np.cos(p), np.sin(t)*np.sin(p), np.cos(t)])
    pole = len(vertices)
    vertices.append([0, 0, -1])
    for i in range(cols):
        a, b = 1+i, 1+(i+1)%cols
        faces.append([0, a, b])
        for _ in range(rows-2):
            faces.extend([[a, a+cols, b], [b, a+cols, b+cols]])
            a, b = a+cols, b+cols
        faces.append([a, pole, b])
    return np.array(vertices), np.array(faces)


def motions():
    # Carrier key poses only. No prescribed paths for either surface or control points.
    f = np.arange(150)
    zeros = np.zeros((len(f), 3))
    def path(values):
        return PchipInterpolator([0, 9, 17, 30, 39, 55, 68, 80, STOP, 149],
                                 [0, 0, *values, 0, 0])(f)
    x = path([.62, -.4, .52, -.58, .2, -.3])
    y = path([-.2, .45, .1, -.3, .34, .16])
    z = path([.32, .1, -.6, .5, -.32, .57])
    pos = np.column_stack([x, y, z])
    angles = np.column_stack([.5*y, .32*z, 1.5*x])
    stop = np.clip((f-10)/12, 0., 1.)
    rng = np.random.default_rng(17)
    cases = {
        'idle': (zeros, zeros),
        'vertical': (pos*[0, 0, 1], zeros),
        'lateral': (pos*[1, 0, 0], zeros),
        'abrupt_stop': (stop[:, None]*[1, 0, 0], zeros),
        'rotation': (zeros, angles),
        'reversal': (np.interp(f, [0, 10, 21, 30, 42], [0, 0, .7, -.6, 0])[:, None]*[1, 0, 0], zeros),
        'irregular': (np.stack([path(rng.uniform(-.75, .75, 6)) for _ in range(3)], 1), zeros),
        'combined': (pos, angles)
    }
    for name, (p, a) in cases.items():
        yield name, p, Rotation.from_rotvec(a).as_matrix()


def legacy(vertices, positions, rotations, edges):
    # Only this comparator uses historical metres and rig-dependent modal semantics.
    root = HERE.parent/'bentham'
    sys.path[:0] = [str(root/name) for name in ('r54d2', 'r54d3', 'r54d4')]
    try:
        from dynamics import f_parameters, settings
        from elastic import fields, excite, constrain
    finally:
        del sys.path[:3]
    scale = .1
    p = vertices*scale
    ref = np.broadcast_to(p, (len(positions), *p.shape))
    carrier = np.tile(np.eye(4), (len(ref), 1, 1))
    carrier[:, :3, :3] = rotations
    carrier[:, :3, 3] = positions*scale
    modes = fields(p, np.ones(len(p)), [0, scale], [.04, -.075, 0], .07)
    coeff = excite(np.zeros_like(positions), carrier, FPS, np.zeros(len(ref)),
                   *f_parameters(settings({})))
    _, delta = constrain(ref, modes, coeff, lambda x:x, np.arange(len(p)), ref, edges)
    return vertices + delta/scale


def norm(a):
    return np.linalg.norm(a, axis=-1)


def metrics(base, faces, edges, mesh, elapsed, stop):
    def areas(x):
        a, b, c = np.moveaxis(x[..., faces, :], -2, 0)
        return np.cross(b-a, c-a)
    def lengths(x):
        return norm(x[..., edges[:, 0], :] - x[..., edges[:, 1], :])
    area = areas(mesh)
    volume = (area*mesh[:, faces[:, 0]]).sum((1, 2))/6
    vol0 = (areas(base)*base[faces[:, 0]]).sum()/6
    strain = abs(lengths(mesh)/lengths(base)-1)
    disp = norm(mesh-base)
    peak = disp.max(axis=1)
    last = np.flatnonzero(peak[stop:] > .001)
    return dict(seconds=round(elapsed, 5), peak=float(peak.max()),
                max_step=float(norm(np.diff(mesh, axis=0)).max()),
                strain=float(strain.max()), drift=float(abs(volume/vol0-1).max()),
                inverted=int(np.count_nonzero((area*areas(base)).sum(-1) <= 0)),
                settling_frames=int(last[-1]+1) if last.size else 0,
                final=float(peak[-1]), affected_fraction=float((disp.max(0) > .001).mean()))


def compare(output):
    from elastic3d import simulate, deform
    output.mkdir(parents=True, exist_ok=False)
    v, t = sphere()
    edges = np.unique(np.sort(t[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)), axis=0)
    report = {}
    for name, positions, rotations in motions():
        stop = dict(idle=0, abrupt_stop=22, reversal=42).get(name, STOP)
        start = perf_counter()
        reference = legacy(v, positions, rotations, edges)
        old = metrics(v, t, edges, reference, perf_counter()-start, stop)
        report[name] = {'F':old}
        gentle = json.loads((HERE/'capabilities.json').read_text())['elastic']['parameters']
        for tag, params in [('A', {}), ('B', gentle)]:
            start = perf_counter()
            controls = simulate(positions, rotations, 1/FPS, CENTERS, params)
            mesh = deform(v, t, CENTERS, controls, params)
            elapsed = perf_counter()-start
            item = metrics(v, t, edges, mesh, elapsed, stop)
            item['axis_peak'] = abs(controls).max((0, 1)).tolist()
            item['stop_hits'] = int((norm(controls) >= .14-1e-9).sum())
            report[name][tag] = item
            if name == 'abrupt_stop':
                item['braking_lag_frames'] = int(controls[stop:, 0, 0].argmax())
            if name == 'combined' and tag == 'B':
                peak = norm(mesh-v).max(1).argmax()
                follow = peak + 5
                np.savez(output/'motion.npz', vertices=v, faces=t, deformed=mesh[[0, peak, follow]])
                np.testing.assert_array_equal(controls, simulate(positions, rotations, 1/FPS, CENTERS, params))
                np.testing.assert_array_equal(mesh, deform(v, t, CENTERS, controls, params))
            print(name, item, flush=True)
            if not (item['inverted'] == 0 and item['final'] < .001 and
                    item['drift'] <= .001001 and item['strain'] <= .170001 and
                    item['peak'] <= .140001 and (item['peak'] > .001) == (name != 'idle')):
                raise RuntimeError(f'Failed deformation gate {name}')
        if name == 'combined':
            np.savez_compressed(output/'review.npz', vertices=v, faces=t, centers=CENTERS,
                                controls=controls, adaptive=mesh, legacy=reference,
                                positions=positions, rotations=rotations)
    (output/'metrics.json').write_text(json.dumps(report, allow_nan=False, indent=2)+'\n')


if __name__ == '__main__':
    compare(Path(sys.argv[1]))
