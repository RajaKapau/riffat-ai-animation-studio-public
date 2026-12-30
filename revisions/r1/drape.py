"""Passive carrier-driven garment modes in Y-up, world PMX coordinates.

Supply one trajectory per articulated section. Preserve rest shape and rig
weights. Return additive world offsets prior to inverse skinning. Rigid
panels must be excluded or assigned a single hinged transform.
"""
import numpy as np
from scipy.spatial.transform import Rotation


def travel(anchor, *, hz, damping, fps, limit, gain=1., substeps=4):
    """Damped lag from sampled support acceleration. No free-running clock."""
    path = np.asarray(anchor, dtype=float)
    if (path.ndim != 2 or path.shape[1] != 3 or len(path) < 3
            or not np.isfinite(path).all() or not (0 < damping <= 1)
            or not (0 < hz < fps/2) or limit <= 0 or gain < 0
            or not isinstance(substeps, int) or substeps < 2):
        raise ValueError('invalid motion or integration settings')
    velocity = np.diff(path, axis=0)*fps
    acceleration = np.diff(velocity, axis=0, prepend=velocity[:1])*fps
    v = np.zeros(3)
    displacement = np.zeros(3)
    response = np.zeros_like(path)
    dt = 1/(fps*substeps)
    omega = 2*np.pi*hz
    # Implicit velocity update damps high frequency keyframe noise.
    for i, a in enumerate(acceleration, 1):
        for _ in range(substeps):
            v -= (gain*a+omega*omega*displacement)*dt
            v /= 1+dt*(2*damping*omega+dt*omega*omega)
            displacement += v*dt
        response[i] = displacement/np.sqrt(1+displacement.dot(displacement)/limit**2)
    return response


def freedom(depth):
    """C1 clamp at anchor and free edge."""
    u = np.clip(np.asarray(depth), 0., 1.)
    return u*u*(3-2*u)


def distribute(response, weight, lag):
    """Phase delay in samples, interpolating only earlier states."""
    w = np.asarray(weight)
    delay = np.broadcast_to(lag, w.shape)
    if (w.ndim != 1 or not np.isfinite(w+delay).all() or np.any(delay < 0)
            or np.any((w < 0) | (w > 1))):
        raise ValueError('invalid support field')
    sample = np.maximum(np.arange(len(response))[:, None]-delay, 0.)
    lo = sample.astype(int)
    hi = np.minimum(lo+1, len(response)-1)
    return ((response[hi]-response[lo])*(sample-lo)[..., None]+response[lo])*w[None, :, None]


def hinge(points, pivot, angle):
    """One section in local coordinates. Angle is a sampled rotation vector."""
    p = np.asarray(points)-np.asarray(pivot)
    return p@Rotation.from_rotvec(angle).as_matrix().transpose(0, 2, 1)-p


def relative_stats(x, origin, rotation, *, mm_per_unit, threshold=.5):
    """Peak excursion about the time mean after inverse carrier transport."""
    local = (x-origin[:, None])@rotation
    peak = np.linalg.norm(local-local.mean(0), axis=2).max(0)*mm_per_unit
    return dict(vertices=len(peak), active=int((peak>threshold).sum()),
                coverage=float((peak>threshold).mean()),
                over_2mm=int((peak>2.).sum()),
                peak_mm_p10_p50_p90_max=np.percentile(peak,[10,50,90,100]).tolist())


def carrier_mix(paths, fractions):
    """Couple waist, leg and torso support points, including their rotation.

    paths contains world positions, sampled at an offset from each carrier
    origin. The bind offset must be transported by that carrier's rotation.
    Use travel() on this result to isolate inertia, not absolute translation.
    """
    weights = np.asarray(fractions, dtype=float)
    points = np.asarray(paths, dtype=float)
    if (points.ndim != 3 or points.shape[2] != 3 or not np.isfinite(points).all()
            or weights.shape != (len(points),) or np.any(weights < 0)
            or not np.isclose(weights.sum(), 1.)):
        raise ValueError('invalid contact mixture')
    return np.einsum('k,kfi->fi', weights, points)


def fan(left, right, mobility, section, delay, inward):
    """Blend bilateral inertial modes through the center of a mantle.

    section is the normalized horizontal panel coordinate. Positive Z
    points away from legs, inward is a nonnegative depth budget per panel
    or vertex. A one-sided guard is not full body collision detection.
    """
    gate, alpha, budget = np.broadcast_arrays(mobility, section, inward)
    if np.any((alpha < 0) | (alpha > 1) | (budget < 0)):
        raise ValueError('invalid field weights')
    d = distribute(left, gate*(1-alpha), delay) + distribute(right, gate*alpha, delay)
    d[:, :, 2] = np.maximum(d[:, :, 2], -budget*gate)
    return d


def wrap(points, wave, radii, *, lift, flare, pivot_radius=None):
    """Layer-coherent angular transport of attached tabs or sash panels.

    Points are waist-local. Supply the same delayed parameters for
    coincident vertices on fitted layers. radii = (lateral, depth).
    """
    radii = np.asarray(radii, dtype=float)
    if radii.shape != (2,) or np.any(radii <= 0) or not np.isfinite(radii).all():
        raise ValueError('invalid waist dimensions')
    x, _, z = np.asarray(points, dtype=float).T
    u = np.asarray(wave, dtype=float)
    if u.ndim != 3 or u.shape[1:] != (len(x), 3):
        raise ValueError('expected one wave per point')
    radius = radii[0] if pivot_radius is None else float(pivot_radius)
    if not np.isfinite(radius) or radius <= 0:
        raise ValueError("invalid pivot radius")
    theta = -u[:, :, 0]/radius
    outward = flare*np.linalg.norm(u, axis=2)
    c, s = np.cos(theta)-1, np.sin(theta)
    return np.stack([x*c+z*s+outward*x/radii[0], lift*u[:, :, 1],
                     -x*s+z*c+outward*z/radii[1]], axis=2)
