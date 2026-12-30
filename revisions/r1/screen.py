"""Discrete geometry and limited Eevee temporal diagnostics."""
import ctypes as ct
from pathlib import Path

import numpy as np


def visibility(positions, triangles, labels, weld, subject, enabled,
               width, height, library, self_groups=()):
    """Project in camera space (metres, camera at negative Z, +Y up).

    Build sight.cpp locally with g++ -std=c++17 -O3 -fPIC -shared.
    Use only a trusted library. Supply welded vertex IDs, triangle group
    labels, subject flags per triangle, and group visibility at each sample.
    Pairs with two non-subject faces are excluded. Each upper triangle entry
    contains count, peak plane overlap in mm, count >=1 mm, in-frame count,
    unoccluded midpoint count, peak unoccluded proxy, frame of that peak.

    Ray checks begin at 1 mm, omit same-group pairs except those in
    self_groups. Alpha and sub-frame contact require separate QC.
    """
    x = np.ascontiguousarray(positions, 'f')
    t, ids, groups = map(np.asarray, (triangles, weld, labels))
    flags = np.asarray(subject)
    visible = np.ascontiguousarray(enabled, 'i')
    if (x.ndim != 3 or x.shape[2] != 3 or not x.size or not np.isfinite(x).all()
            or not np.isfinite([width, height]).all() or min(width, height) <= 0
            or t.ndim != 2 or t.shape[1] != 3 or not t.size
            or groups.shape != (len(t),) or ids.shape != (x.shape[1],)
            or flags.shape != (len(t),) or visible.ndim != 2
            or visible.shape[0] != len(x) or not 0 < visible.shape[1] <= 256
            or any(a.dtype.kind not in 'iu' or a.min() < 0 or a.max() >= 2**31
                   for a in (t, ids, groups))
            or t.max() >= x.shape[1] or groups.max() >= visible.shape[1]
            or x.size >= 2**31 or len(t) >= 2**30):
        raise ValueError('invalid camera or mesh buffers')
    table = np.ascontiguousarray(np.column_stack([t, groups]), 'i')
    ids = np.ascontiguousarray(ids, 'i')
    kind = np.where(flags, 1, 2).astype('i')
    n = visible.shape[1]
    test_self = np.isin(np.arange(n), self_groups).astype('i')
    output = np.zeros((len(x), n, n, 7))
    fn = ct.CDLL(str(Path(library).resolve())).screen
    p, i, d = ct.c_void_p, ct.c_int, ct.c_double
    fn.argtypes = [p, p, i, p, p, p, i, i, i, p, p, d, d, p]
    fn.restype = None
    fn(x.ctypes.data, table.ctypes.data, len(t), ids.ctypes.data, kind.ctypes.data,
       x.ctypes.data, len(x), x.shape[1], n, visible.ctypes.data, test_self.ctypes.data, width, height,
       output.ctypes.data)
    return output


def temporal(rgb, mask):
    """Screen consecutive sRGB crops for changes in a shared stable region.

    Values in [0,255]. Use a tracked or common intersection mask. Changes
    also include actual animation and sampling noise. Never certify flicker
    from a threshold alone.
    """
    x, valid = np.asarray(rgb, float), np.asarray(mask, bool)
    if (x.ndim != 4 or x.shape[-1] != 3 or len(x) < 2
            or valid.shape != x.shape[1:3] or not valid.any()
            or not np.isfinite(x).all() or x.min() < 0 or x.max() > 255):
        raise ValueError('invalid crop or mask')
    luma = x[:, valid] @ [.2126, .7152, .0722]
    delta = np.diff(luma, axis=0)
    return dict(pixels=int(valid.sum()), mean_luma=luma.mean(1).tolist(),
                median_change=np.median(abs(delta), axis=1).tolist(),
                p95_change=np.percentile(abs(delta), 95, axis=1).tolist(),
                signed_change=delta.mean(1).tolist())
