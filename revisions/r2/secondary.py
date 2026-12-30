"""Calibrated transitions relative to measured carrier-local response."""
import json
from pathlib import Path
import numpy as np

_TRANSITIONS = json.loads(Path(__file__).with_suffix('.json').read_text())


def step(group, frequency, damping, limit, inertia=None):
    """Return controls for one R1→R2 step. No extrapolation to arbitrary levels."""
    control = _TRANSITIONS[group]
    if (not np.isfinite([frequency, damping, limit]).all()
            or min(frequency, damping, limit) <= 0 or damping > 1
            or ('inertia' in control) != (inertia is not None)):
        raise ValueError('invalid reference calibration')
    result = (frequency*control['frequency'], damping*control['damping'],
              limit*control['limit'])
    if inertia is None:
        return result
    if not np.isfinite(inertia) or inertia <= 0:
        raise ValueError('invalid forcing')
    return (*result, inertia*control['inertia'])


def vertical_reframe(knees, y_pixels, height, resolution, bottom_margin=0):
    """Vertical change in projected PMX units, keeping pitch and ortho span.

    knees is frame × landmark in R1 screen pixels. y_pixels holds the protected
    upper silhouettes. Target the median knee position with an optional margin.
    Translate the camera along its local up axis by the result.
    """
    k, y = np.asarray(knees), np.asarray(y_pixels)
    if (k.ndim != 2 or not k.size or y.ndim != 2 or not y.size or len(y) != len(k)
            or not np.isfinite(k).all() or not np.isfinite(y).all()
            or not np.isfinite([height, resolution, bottom_margin]).all()
            or min(height, resolution) <= 0 or not 0 <= bottom_margin < resolution):
        raise ValueError('invalid framing')
    delta = resolution - bottom_margin - np.median(k)
    if delta <= 0 or y.min()+delta < 0 or k.max()+delta > resolution+.01:
        raise ValueError('requested shift clips protected landmarks or is not upward')
    return float(delta*height/resolution)


def capsule_refit(centers, radii, half_lengths, axes, warp, samples=32):
    """Refit a static carrier capsule to a local contour displacement.

    Sample rings on the cylindrical part and both hemispheres. Use mean
    translation plus maximum residual orthogonal distance to the centerline.
    This is a discrete proxy fit, not a continuous contact guarantee.
    """
    c, r, h, a = (np.asarray(x, float) for x in (centers, radii, half_lengths, axes))
    if (c.ndim != 2 or c.shape[1] != 3 or a.shape != c.shape or r.shape != (len(c),)
            or h.shape != r.shape or samples < 8 or not c.size
            or not all(np.isfinite(x).all() for x in (c, r, h, a))
            or np.any(r <= 0) or np.any(h < 0)
            or not np.allclose(np.linalg.norm(a, axis=1), 1)):
        raise ValueError('invalid capsules')
    u = np.cross(a, np.eye(3)[np.argmin(abs(a), axis=1)])
    u /= np.linalg.norm(u, axis=1)[:, None]
    v = np.cross(a, u)
    angle = 2*np.pi*np.arange(samples)/samples
    radial = u[:,None]*np.cos(angle)[:,None] + v[:,None]*np.sin(angle)[:,None]
    theta = np.linspace(0, np.pi/2, samples//4+1)
    height = np.concatenate([h[:,None]+r[:,None]*np.sin(theta),
                             h[:,None]*np.linspace(.25,.75,3)], axis=1)
    radius = r[:,None]*np.r_[np.cos(theta), np.ones(3)]
    points = np.concatenate([c[:,None,None] + sign*height[:,:,None,None]*a[:,None,None]
                              + radius[:,:,None,None]*radial[:,None] for sign in (-1, 1)], axis=1)
    points = points.reshape(len(c), -1, 3)
    delta = np.asarray(warp(points))
    if delta.shape != points.shape or not np.isfinite(delta).all():
        raise ValueError('invalid displacement')
    center = c + delta.mean(1)
    rel = points + delta - center[:,None]
    t = np.clip((rel*a[:,None]).sum(-1), -h[:,None], h[:,None])
    return center, np.linalg.norm(rel-t[:,:,None]*a[:,None], axis=-1).max(axis=1)
