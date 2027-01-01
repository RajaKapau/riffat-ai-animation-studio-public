"""Inspect the layout before choosing a strand axis. No mesh edits."""
import numpy as np


def flow_stats(points, uv, triangles, up=(0, 0, 1)):
    """Area where texture V tracks up better than U, excluding singular triangles."""
    xyz = np.asarray(points, float)[triangles]
    tex = np.asarray(uv, float)[triangles]
    e = xyz[:, 1:] - xyz[:, :1]
    t = tex[:, 1:] - tex[:, :1]
    area = np.linalg.norm(np.cross(e[:, 0], e[:, 1]), axis=1)
    valid = (abs(np.linalg.det(t)) > 1e-12) & (area > 1e-12)
    if not valid.any():
        raise ValueError('no usable UV basis')
    deriv = np.linalg.solve(t[valid], e[valid])
    alignment = abs(deriv @ up) / np.linalg.norm(deriv, axis=2)
    return dict(v_fraction=float(np.average(alignment[:, 1] > alignment[:, 0],
                                            weights=area[valid])),
                skipped=int((~valid).sum()))
