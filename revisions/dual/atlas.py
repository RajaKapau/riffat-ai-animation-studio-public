"""Recover a second atlas only from a verified one-to-one vertex match."""
import numpy as np


def face_atlas(points, uv0, indices, source_points, source_uv0, source_uv1):
    """All coordinates must already be in the same units, axes and UV convention.

    Indices follow the UE export's point order. Do not interpolate across
    islands or rely on a nearest-point lookup at coincident vertices.
    """
    dst, src, uv, first, second = [
        np.asarray(x, dtype=float) for x in (points, source_points, uv0, source_uv0, source_uv1)]
    ids = np.asarray(indices)
    if (ids.ndim != 1 or not ids.size or ids.dtype.kind not in 'iu'
            or ids.min() < 0 or ids.max() >= len(dst) or len(np.unique(ids)) != len(ids)):
        raise ValueError('expected unique destination indices')
    if (dst.shape != (len(dst), 3) or uv.shape != (len(dst), 2)
            or src.shape != (len(ids), 3) or first.shape != (len(ids), 2)
            or second.shape != first.shape or not all(np.isfinite(x).all()
                                                      for x in (src, dst, uv, first, second))):
        raise ValueError('inconsistent or non-finite data')
    if not np.array_equal(dst[ids], src) or not np.array_equal(uv[ids], first):
        raise ValueError('unverified correspondence')
    result = uv.copy()
    result[ids] = second
    return result
