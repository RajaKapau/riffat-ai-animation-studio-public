"""Local correction probe only. Return a detached, tapered trial for comparison."""
import numpy as np


def probe(points, normals, selection, distance, max_distance):
    x, n = np.asarray(points, float), np.asarray(normals, float)
    w = np.asarray(selection, float)
    if (x.shape != n.shape or x.ndim != 2 or x.shape[1] != 3
            or w.shape != (len(x),) or not np.isfinite(w).all()
            or not np.isfinite(x).all() or not np.isfinite(n).all()
            or not np.isfinite([distance, max_distance]).all()
            or abs(distance) > max_distance or w.min() < 0 or w.max() > 1):
        raise ValueError('invalid local probe')
    if not np.any(w > 0) or not np.any(w == 0):
        raise ValueError('must preserve anchors and isolate a local patch')
    lengths = np.linalg.norm(n, axis=1)
    if (lengths[w > 0] < 1e-8).any():
        raise ValueError('missing normal')
    return x + n * (distance * w / np.maximum(lengths, 1e-8))[:, None]
