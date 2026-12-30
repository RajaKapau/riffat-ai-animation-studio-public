"""Quantify rigid and residual motion against the same statically fitted mesh."""
import numpy as np
from scipy.optimize import minimize_scalar


def split(reference, posed):
    """Per-frame proper Kabsch rotation and displacement of the centroid.

    Row-vector convention. Returned components sum to posed minus reference.
    Use separate fits per independent anatomical side to avoid cancellation.
    """
    x, y = np.asarray(reference, float), np.asarray(posed, float)
    if (x.ndim != 3 or x.shape != y.shape or x.shape[1] < 3 or x.shape[2] != 3
            or not np.isfinite(x).all() or not np.isfinite(y).all()):
        raise ValueError('invalid position arrays')
    left, right = (v.mean(1, keepdims=True) for v in (x, y))
    a, b = x-left, y-right
    u, singular, vh = np.linalg.svd(a.transpose(0, 2, 1) @ b)
    if np.any(singular[:, 1] <= 0):
        raise ValueError('indeterminate rotation')
    u[:, :, -1] *= np.sign(np.linalg.det(u @ vh))[:, None]
    fitted = a @ (u @ vh)
    return right-left, fitted-a, b-fitted


def lag(inner, outer, window=6.):
    """Interpolated outer lag and Pearson correlation for non-constant traces."""
    t = np.arange(len(inner))
    if (np.shape(inner) != np.shape(outer) or np.ndim(inner) != 1
            or window <= 0 or len(inner) <= 2*window
            or not np.isfinite([inner, outer]).all()):
        raise ValueError('invalid window or input')
    if min(np.std(inner), np.std(outer)) <= 1e-9:
        return None

    def loss(dt):
        est = np.interp(t+dt, t, outer)
        return -np.corrcoef(inner, est)[0, 1] if np.std(est) > 1e-9 else 1.

    result = minimize_scalar(loss, bounds=(-window, window), method='bounded')
    return dict(outward_lag_frames=float(result.x), correlation=float(-result.fun))
