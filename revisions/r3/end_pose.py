"""Event-relative roll around the viewing axis of a Y-up rig."""
import numpy as np
from scipy.spatial.transform import Rotation


def finish_roll(rot, start, stop, degrees):
    """Return absolute head rotation and delta, using projected right as reference."""
    r = np.asarray(rot, float)
    if (r.ndim != 3 or r.shape[1:] != (3, 3) or not 0 <= start < stop < len(r)
            or not np.isfinite(r).all() or not np.isfinite(degrees)
            or np.any(np.linalg.norm(r[:, :2, 0], axis=1) < 1e-6)):
        raise ValueError('invalid pose or interval')
    x = np.clip((np.arange(len(r))-start)/(stop-start), 0., 1.)
    weight = x**3 * (10. + x*(-15. + 6.*x))
    initial = np.arctan2(r[:, 1, 0], r[:, 0, 0])
    delta = (np.deg2rad(degrees) - initial + np.pi) % (2*np.pi) - np.pi
    change = Rotation.from_euler('z', (weight*delta)[:, None]).as_matrix()
    return change @ r, change
