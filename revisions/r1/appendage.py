"""Carrier-space appendage flexion and measured coverage, with no rig-specific names."""
import numpy as np
from scipy.spatial.transform import Rotation


def _smooth(a):
    x = np.clip(a, 0., 1.)
    return x*x*(3.-2*x)


def carrier_space(vertices, origins, rotations):
    """Remove the animated carrier's complete rigid transform for every sample."""
    x, p, r = map(np.asarray, (vertices, origins, rotations))
    if (x.ndim != 3 or x.shape[-1] != 3 or p.shape != (len(x), 3)
            or r.shape != (len(x), 3, 3)):
        raise ValueError('expected matching samples of positions and orientation')
    return (x-p[:, None]) @ r


def audit(local, free, mm_per_unit, threshold_mm):
    """Use deviation from the time mean to exclude gravity sag and static fitting."""
    x, mask = np.asarray(local), np.asarray(free, dtype=bool)
    if (x.ndim != 3 or x.shape[2] != 3 or len(x) < 2 or mask.shape != (x.shape[1],)
            or not np.isfinite(x).all() or mm_per_unit <= 0 or threshold_mm <= 0):
        raise ValueError('invalid coverage inputs')
    amp = np.linalg.norm(x-x.mean(axis=0), axis=-1).max(0)*mm_per_unit
    changed = int(np.count_nonzero(amp[mask] >= threshold_mm))
    stats = dict(zip(('p10', 'p50', 'p90', 'max'),
                     np.percentile(amp[mask], [10, 50, 90, 100]).tolist())) if mask.any() else {}
    return dict(total=len(mask), anchors=int((~mask).sum()), flexible=int(mask.sum()),
                moving=changed, coverage=changed/int(mask.sum()) if mask.any() else None,
                peak_mm=stats, threshold_mm=threshold_mm,
                peak_delta_anchor_mm=float(amp[~mask].max(initial=0.)))


def inertial_modes(origins, rotations, root, tip, fps, frequency, damping,
                   max_radians, modes=3):
    """Angular flexion from carrier acceleration at distributed material points.

    The acceleration contains translational, tangential and centripetal terms.
    Independent damped modes model the increasing phase delay to the free end.
    No periodic input. Assumes rest offsets relative to the carrier's origin.
    """
    p, r = np.asarray(origins), np.asarray(rotations)
    a = np.asarray(root, float)
    axis = np.asarray(tip, float)-a
    length = np.linalg.norm(axis)
    if (len(p) < 3 or p.shape != (len(r), 3) or r.shape != (len(r), 3, 3)
            or a.shape != (3,) or axis.shape != (3,) or length < 1.e-6
            or not 0 < frequency < fps/3 or not 0 < damping <= 1.
            or not 0 < max_radians <= np.pi/2 or not 1 <= modes <= 12
            or not all(np.isfinite(v).all() for v in (p, r, a, axis))):
        raise ValueError('invalid beam or clock')
    span = (np.arange(modes)+.5)/modes
    lever = a + (.45 + .55*span[:, None])*axis
    world = p[:, None] + lever @ r.transpose(0, 2, 1)
    acc = np.zeros_like(world)
    acc[1:-1] = np.diff(world, n=2, axis=0)*fps**2
    forcing = -np.cross(axis/length, acc @ r)/length
    omega = 2*np.pi*frequency*(1.24-.48*span[:, None])
    steps = max(4, int(np.ceil(omega.max()/fps/.15)))
    dt = 1./fps/steps
    q = np.zeros_like(forcing)
    vel = np.zeros_like(q[0])
    for f in range(1, len(p)):
        u = q[f-1].copy()
        for step in range(1, steps+1):
            drive = forcing[f-1] + (forcing[f]-forcing[f-1])*(step/steps)
            vel += dt*(drive - omega**2*u - 2*damping*omega*vel)
            u += dt*vel
        q[f] = u
    mag = np.linalg.norm(q, axis=-1, keepdims=True)/max_radians
    return q*np.tanh(mag)/np.maximum(mag, 1.e-12)


def bend(local, root, tip, angles, fraction=None):
    """Apply distributed rotations, with smooth transitions near each joint.

    Local mesh may be a static bind shape or an existing animated bake (F,V,3).
    Pass one material coordinate per point for layered shells and curved fibers.
    """
    points, angles = np.asarray(local, float), np.asarray(angles)
    a = np.asarray(root, float)
    axis = np.asarray(tip, float)-a
    if (angles.ndim != 3 or angles.shape[2] != 3 or not angles.shape[1]
            or points.ndim not in (2, 3) or points.shape[-1] != 3
            or np.dot(axis, axis) < 1.e-12 or not np.isfinite(angles).all()):
        raise ValueError('invalid bend geometry')
    x = np.broadcast_to(points, (len(angles), *points.shape[-2:])).copy()
    f = ((x[0]-a) @ axis)/np.dot(axis, axis) if fraction is None else np.asarray(fraction)
    if f.shape != (x.shape[1],) or not np.isfinite(f).all():
        raise ValueError('invalid span coordinates')
    count = angles.shape[1]
    for k in reversed(range(count)):
        pivot = a + axis*(k/count)
        weight = _smooth((f*count-k)*1.55)[None, :, None]
        rot = Rotation.from_rotvec(angles[:, k, :]/count).as_matrix()
        x += weight*((x-pivot) @ rot.transpose(0, 2, 1) - (x-pivot))
    return x
