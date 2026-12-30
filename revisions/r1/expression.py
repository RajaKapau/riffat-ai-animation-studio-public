"""Coordinate lid closure, asymmetric mouth shapes and gaze on one source clock."""
import numpy as np
from scipy.spatial.transform import Rotation


def calibrate(curves, roles, gains, smile_share=.90, asymmetry=.49):
    """Use semantic roles so a different face rig can supply different mappings."""
    x = np.asarray(curves, float)
    if (x.ndim != 2 or not np.isfinite(x).all() or not 0 <= smile_share <= 1
            or not 0 <= asymmetry <= 1 or len(set(roles.values())) != len(roles)):
        raise ValueError("invalid facial input")
    z = x.copy()
    for name, gain in gains.items():
        if not 0 <= gain <= 2:
            raise ValueError("invalid gain")
        z[:, roles[name]] *= gain
    i, j = roles['blink'], roles['smile_lid']
    # Both represent closure, but with different lash trajectories.
    smile = x[:, j]
    closure = np.clip(x[:, i]+smile, 0., 1.)
    mix = smile_share*np.clip(smile/.5, 0., 1.)
    z[:, j] = closure*mix
    z[:, i] = closure-z[:, j]
    for name in ['squint', 'lower_lid', 'surprise']:
        z[:, roles[name]] *= 1.-closure
    i, j = roles['right'], roles['left']
    mid = (z[:, i]+z[:, j])*.5
    diff = (z[:, i]-z[:, j])*.5*asymmetry
    z[:, i], z[:, j] = mid+diff, mid-diff
    return z


def gaze_adjustment(relative_rotation, scale, max_degrees):
    """Return a parent-local correction. Compress excursions smoothly at the rim."""
    if scale <= 0 or max_degrees <= 0:
        raise ValueError("positive gain and limit required")
    current = Rotation.from_matrix(relative_rotation)
    w = current.as_rotvec()*scale
    angle = np.linalg.norm(w, axis=1, keepdims=True)
    limit = np.deg2rad(max_degrees)
    w *= limit*np.tanh(angle/limit)/np.maximum(angle, 1.e-12)
    return (Rotation.from_rotvec(w)*current.inv()).as_matrix()
