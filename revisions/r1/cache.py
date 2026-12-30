"""Bind-space residuals shared between takes, with an explicit error budget."""
import numpy as np


def reduce_motion(samples, tolerance, name, ids):
    n, m, axes = samples.shape
    if (axes != 3 or tolerance <= 0 or not np.isfinite(samples).all()
            or len(ids) != m or len(set(ids)) != m):
        raise ValueError('invalid motion samples')
    x = samples.reshape(n, -1).astype(float)
    _, u = np.linalg.eigh(x @ x.T)
    u = u[:, ::-1].copy()
    # Keep the spatial basis and all source samples. Never time-decimate.
    residual = x.copy()
    modes = []
    for i in range(0, n, 6):
        basis = u[:, i:i+6]
        mode = basis.T @ x
        residual -= basis @ mode
        modes.append(mode)
        if abs(residual).max() < tolerance:
            break
    keys = np.vstack(modes).reshape(-1, m, 3)
    return dict(delta=keys.astype('f'), strength=u[:, :len(keys)].astype('f'),
                names=[f'{name} {k:03}' for k in range(len(keys))],
                ids=ids, max_error=float(abs(residual).max()))


def unskin(delta, rotations, weights):
    """Invert the normalized blended LBS rotation on displacement vectors."""
    if len(delta) != len(rotations) or weights.shape != (delta.shape[1], rotations.shape[1]):
        raise ValueError('incompatible skinning arrays')
    out = np.empty_like(delta, dtype=float)
    for i, frame in enumerate(delta):
        local = (weights @ rotations[i].reshape(-1, 9)).reshape(-1, 3, 3)
        out[i] = np.linalg.solve(local, frame[..., None])[..., 0]
    return out
