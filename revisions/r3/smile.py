"""Blend a closing expression and shape the mouth in Y-up bind space."""
import numpy as np


def finish_expression(curves, roles, target, start, stop):
    """Crossfade selected semantic channels and leave unrelated curves intact."""
    x = np.asarray(curves, float)
    if (x.ndim != 2 or not np.isfinite(x).all() or not 0 <= start < stop < len(x)
            or not set(target).issubset(roles) or len(set(roles.values())) != len(roles)):
        raise ValueError("invalid expression or frame interval")
    t = np.clip((np.arange(len(x))-start)/(stop-start), 0., 1.)
    weight = t**3 * (10. + t*(-15. + 6.*t))
    out = x.copy()
    for role, value in target.items():
        i = roles[role]
        if not 0 <= i < x.shape[1] or not 0 <= value <= 1:
            raise ValueError("invalid expression channel or weight")
        out[:, i] = x[:, i]*(1.-weight) + value*weight
    return out, weight


def cat_smile(vertices, center, half_width, lift_fraction):
    """Generate a symmetric two-arc offset on a closed mouth, including UV splits.

    Supply face vertices, seam midpoint and rest half-width in the same units.
    Both lips follow the same curve. Compact falloff protects nearby features.
    """
    v = np.asarray(vertices, float)
    c = np.asarray(center, float)
    if (v.ndim != 2 or v.shape[1] != 3 or c.shape != (3,) or not np.isfinite(v).all()
            or not np.isfinite(c).all() or not 0 < half_width < np.inf
            or not 0 <= lift_fraction <= .25):
        raise ValueError("invalid mouth shape or scale")
    x, y, z = np.abs(v-c).T / half_width

    def falloff(dist, inner, outer):
        t = np.clip((outer-dist)/(outer-inner), 0., 1.)
        return t*t*(3.-2.*t)

    mask = falloff(x, .85, 1.45) * falloff(y, .07, 1.12) * falloff(z, .4, .95)
    profile = np.cos(2.*np.pi*np.minimum(x, 1.)) * falloff(x, .56, 1.05)
    out = np.zeros_like(v)
    out[:, 1] = half_width*lift_fraction*mask*profile
    return out
