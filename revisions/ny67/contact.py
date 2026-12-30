"""Reach correction in bind-space units. Keep the sampled animation clock."""
import numpy as np
from scipy.spatial.transform import Rotation


def smooth(t, start, stop):
    if start >= stop:
        raise ValueError('expected increasing interval')
    u = np.clip((np.asarray(t)-start)/(stop-start), 0., 1.)
    return u*u*(3-2*u)


def unit(x):
    n = np.linalg.norm(x, axis=-1, keepdims=True)
    if np.any(n < 1e-8):
        raise ValueError('degenerate reach or bend plane')
    return x/n


def align(a, b):
    a, b = unit(a), unit(b)
    q = np.concatenate((np.cross(a, b), 1+(a*b).sum(-1, keepdims=True)), axis=-1)
    return Rotation.from_quat(unit(q)).as_matrix()


def reach(shoulder, elbow, wrist, target):
    """Two-link IK, following the source elbow pole, with minimal twist."""
    upper, lower = elbow-shoulder, wrist-elbow
    a, b, d = (np.linalg.norm(x, axis=-1, keepdims=True)
               for x in (upper, lower, target-shoulder))
    if not np.isfinite(a+b+d).all() or np.any((d <= abs(a-b)) | (d >= a+b)):
        raise ValueError('target outside workspace')
    axis = unit(target-shoulder)
    pole = unit(upper-axis*(upper*axis).sum(-1, keepdims=True))
    along = (d*d+a*a-b*b)/(2*d)
    joint = shoulder+axis*along+pole*np.sqrt(np.maximum(0., a*a-along*along))
    return align(upper, joint-shoulder), align(lower, target-joint)


def support_offset(base, moving, library):
    """Signed translation along Z to reach first contact from above.

    Triangles in a common local coordinate system. Rotate the contact
    normal to +Z before calling. Pass only a trusted build of support.cpp.
    """
    import ctypes as ct
    from pathlib import Path
    triangles = [np.ascontiguousarray(a, dtype=np.float64) for a in (base, moving)]
    for a in triangles:
        if a.ndim != 3 or a.shape[1:] != (3, 3) or not np.isfinite(a).all():
            raise ValueError('expected finite triangles')
    fn = ct.CDLL(str(Path(library).resolve())).seat
    fn.argtypes = [ct.c_void_p, ct.c_int]*2
    fn.restype = ct.c_double
    a, b = triangles
    distance = fn(a.ctypes.data, len(a), b.ctypes.data, len(b))
    if not np.isfinite(distance):
        raise ValueError('no projected contact')
    return distance
