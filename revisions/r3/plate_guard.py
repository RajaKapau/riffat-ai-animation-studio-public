"""Attenuate additional mantle travel at structural plate joins."""
import numpy as np


def guard(delta, rest, mantle, bounds, retention):
    """Local mirrored support in bind axes. Preserve authored rig motion."""
    if (delta.ndim != 3 or delta.shape[1:] != rest.shape or rest.shape[-1] != 3
            or mantle.shape != rest.shape[:1] or len(bounds) != 6
            or not np.isfinite(bounds).all() or not 0 <= retention <= 1):
        raise ValueError('invalid plate calibration')
    x0, x1, bottom, low, high, top = bounds
    if not (0 <= x0 < x1 and bottom < low <= high < top):
        raise ValueError('invalid plate bounds')

    def ease(t):
        u = np.clip(t, 0., 1.)
        return u*u*(3.-2.*u)

    x, y, _ = rest.T
    weight = ease((abs(x)-x0)/(x1-x0))*mantle
    weight *= ease((top-y)/(top-high))*ease((y-bottom)/(low-bottom))
    return delta*(1.-(1.-retention)*weight[:, None])
