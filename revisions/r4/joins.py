"""Clearance corrections on R3 mantle and shoulder tassel fields, PMX axes."""
import numpy as np


def smooth(x):
    t = np.clip(x, 0., 1.)
    return t*t*(3.-2.*t)


def clearance(rest, delta, mantle, fringe, shoulder, inset=.09, setback=.24):
    """Shoulder carries each tassel's bind-space outward direction into world."""
    if (rest.shape != delta.shape[1:] or rest.shape[-1] != 3
            or mantle.shape != fringe.shape or mantle.shape != rest.shape[:1]
            or (mantle & fringe).any() or shoulder.shape != (len(delta), 2, 3, 3)
            or not np.isfinite(delta).all() or min(inset, setback) < 0):
        raise ValueError('invalid layer inputs')
    x, y, z = rest.T
    w = smooth((abs(x)-1.75)/1.6)*smooth((13.14-y)/1.55)*smooth((y-8.2)/2.1)*mantle
    out = delta.copy()
    out[..., 0] -= inset*w*np.sign(x)
    out[..., 2] += setback*w
    for i, side in enumerate((-1, 1)):
        ids = fringe & (x*side > 0)
        n = np.stack([side*np.full_like(z[ids], .34), np.zeros_like(z[ids]),
                      np.tanh(6*z[ids])], axis=-1)
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        normal = n @ shoulder[:, i].transpose(0, 2, 1)
        inward = np.minimum(0., (normal*delta[:, ids]).sum(-1))
        out[:, ids] -= .68*inward[..., None]*normal
    return out
