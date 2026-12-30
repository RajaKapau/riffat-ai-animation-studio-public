"""Causal flexion of paired ear shells and independently welded hair cards.

Positions use head-local bind coordinates, +Y up, nose toward -Z. Angular
drivers come from the R1 distributed inertial model, with extra propagation
time along the material. The carrier already contains authored facial turns.
"""
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

_path = Path(__file__).resolve()
_spec = spec_from_file_location('_beam', _path.parents[1]/'r1'/'appendage.py')
beam = module_from_spec(_spec)
_spec.loader.exec_module(beam)
settings = json.loads(_path.with_suffix('.json').read_text())


def propagate(q, fps, duration):
    """Transport angular response downstream through damped sections."""
    u = q.copy()
    n = q.shape[1]
    lag = fps*duration/n
    for j in range(1, n):
        incoming = .76*u[:, j-1] + .24*q[:, j]
        for i in range(1, len(u)):
            u[i, j] = (incoming[i]+lag*u[i-1, j])/(1.+lag)
    return u


def arc(bind, root, tip, f, q):
    """Integrate segment tangents, then turn cross sections about the curve.

    The first short interval is clamped. The two faces and the fluff share
    the same centerline and moving frame, regardless of their PMX weights.
    """
    axis = tip-root
    anchor = settings['ear_clamp']
    n = q.shape[1]
    span = np.linspace(0., 1., n+1)
    rot = np.zeros((len(q), n+1, 3))
    # Integrate joint curvature along the spine with distributed compliance.
    rot[:, 1:] = np.cumsum(q, axis=1)*settings['ear_tip_leverage']/n
    matrices = Rotation.from_rotvec(rot.reshape(-1, 3)).as_matrix().reshape(len(q), n+1, 3, 3)
    tangent = matrices@axis
    offset = np.zeros_like(rot)
    offset[:, 1:] = np.cumsum(.5*(tangent[:, 1:]+tangent[:, :-1])-axis, axis=1)*(1-anchor)/n
    # Interpolate neighboring sections as displacements of bind points.
    result = np.broadcast_to(bind, (len(q), *bind.shape)).copy()
    material = (f-anchor)*n/(1-anchor)
    for j, s in enumerate(span):
        w = np.maximum(0., 1.-abs(np.clip(material, 0., n)-j))
        use = w > 0.
        v = bind[use]-(root+(anchor+(1-anchor)*s)*axis)
        shift = v@matrices[:, j].transpose(0, 2, 1)-v + offset[:, j, None]
        result[:, use] += shift*w[use, None]
    return result


def solve(kind, local, bind, islands, origins, orientations, pivot,
          root, tip, reference, fps, mm_per_unit):
    """Supply original R1 controls and connected component IDs after welding."""
    bind, local, islands = map(np.asarray, (bind, local, islands))
    root, tip, pivot = (np.asarray(v, float) for v in (root, tip, pivot))
    if (local.shape != (len(origins), len(bind), 3) or bind.shape != local.shape[1:]
            or not len(bind) or islands.shape != (len(bind),)
            or not all(np.isfinite(v).all() for v in (bind, local, islands, mm_per_unit))
            or mm_per_unit <= 0 or abs(tip[1]-root[1]) < 1.e-7):
        raise ValueError('bad strand inputs')
    f = (bind[:, 1]-root[1])/(tip[1]-root[1])
    ear = kind == 'ear'
    hz, damp, limit = np.asarray(reference)*(
        settings['ear_r1_multipliers'] if ear else 1.)

    def response(end, frequency):
        q = beam.inertial_modes(origins, orientations, root-pivot, end-pivot,
                                fps, frequency, damp, limit, settings['ear_modes'] if ear else 4)
        duration = settings['ear_transfer_seconds' if ear else 'card_transfer_seconds']
        return propagate(q, fps, duration*hz/frequency)

    if ear:
        z = arc(bind, root, tip, f, response(tip, hz))
        # Ease inward flexion before reaching the opposite ear.
        sign = np.sign(root[0])
        room = sign*bind[:, 0]-abs(root[0])*settings['ear_inner_guard']
        dx = sign*(z[..., 0]-bind[:, 0])
        soft = np.maximum(.5*room, .001)
        beyond = np.minimum(0., dx+soft)
        z[..., 0] += sign*(soft*np.tanh(beyond/soft)-beyond)
        return z, [float(hz)]
    share = settings['card_share'][kind]
    base = bind+(local-bind)*beam._smooth(f/(.18 if kind == 'rear' else .26))[None, :, None]
    extra = beam.bend(base, root, tip, response(tip, hz), f)-base
    rates = []
    if share:
        for label in np.unique(islands):
            idx = np.flatnonzero(islands == label)
            length = np.percentile(f[idx], 95)
            distal = bind[idx[f[idx] >= length]].mean(0)
            # Use both reach and width. Adjacent cards of the same length can
            # carry different mass. No randomness or periodic forcing.
            width = np.ptp(bind[idx, 0])/abs(tip[1]-root[1])
            rate = hz*np.clip(1.06+.52*(1-length)-.24*width, *settings['frequency_range'])
            end = tip+.52*(distal-tip)
            end[1] = tip[1]
            part = base[:, idx]
            flex = beam.bend(part, root, end, response(end, rate), f[idx])-part
            extra[:, idx] += share*(flex-extra[:, idx])
            rates.append(float(rate))
    if kind == 'bangs':
        margin = settings['fringe_clearance_mm']/mm_per_unit
        extra[..., 2] = (np.minimum(extra[..., 2], 0.)-.24*abs(extra[..., 0])
                         - margin*beam._smooth((f-.18)/.55))
    if kind == 'side':
        sign = np.sign(root[0])
        cheek = beam._smooth((base[..., 1]-tip[1]+20/mm_per_unit)/(88/mm_per_unit))
        motion = extra[..., 0]*sign
        clearance = settings['cheek_clearance_mm']/mm_per_unit*beam._smooth((f-.08)/.51)
        extra[..., 0] += cheek*sign*(clearance-np.minimum(motion, 0.))
        extra[..., 2] -= .22*abs(extra[..., 0])*cheek
    return base+extra, (rates or [float(hz)])
