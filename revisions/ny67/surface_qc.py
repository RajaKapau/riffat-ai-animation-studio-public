"""Discrete surface QC for skinned poses. Input lengths must be in metres.

Build the existing CPU audit kernel with
g++ -std=c++17 -fPIC -shared -O3 revisions/bentham/r54c1/contact.cpp -o contact.so
Never load a shared object from the asset package.
"""
import ctypes as ct
from pathlib import Path

import numpy as np


def crossings(library, rest, triangles, groups, poses):
    """Return rest then each pose, with upper triangular per-group counters.

    Channels: proper crossings, peak plane overlap proxy (mm), sum of proxies,
    crossings with proxy >1 mm. Excludes shared welded vertices and coplanarity.
    This does not measure visible clipping, enclosed geometry or inter-frame CCD.
    """
    base = np.ascontiguousarray(rest, np.float32)
    poses = np.asarray(poses, np.float32)
    if (base.ndim != 2 or base.shape[1] != 3 or poses.ndim != 3
            or poses.shape[1:] != base.shape or not np.isfinite(base).all()
            or not np.isfinite(poses).all()):
        raise ValueError("Expected finite V×3 rest positions and F×V×3 poses")
    tri, labels = np.asarray(triangles), np.asarray(groups)
    if (not tri.size or tri.ndim != 2 or tri.shape[1] != 3 or labels.shape != (len(tri),)
            or any(x.dtype.kind not in 'iu' or x.min() < 0 for x in (tri, labels))
            or tri.max() >= len(base) or labels.max() > 255):
        raise ValueError("Invalid triangles or group IDs")
    n = int(labels.max()) + 1
    faces = np.ascontiguousarray(np.column_stack((tri, labels)), np.int32)
    weld = np.unique(base, axis=0, return_inverse=True)[1].ravel().astype(np.int32)
    moving = np.ones(len(tri), dtype=np.int32)
    out = np.zeros((1+len(poses), n, n, 4))
    run = ct.CDLL(str(Path(library).resolve())).audit
    run.restype = None
    p, i = ct.c_void_p, ct.c_int
    run.argtypes = [p, p, i, p, p, p, i, i, i, i, p]
    for xyz, dest in [(base[None], out[:1]), (np.ascontiguousarray(poses), out[1:])]:
        run(base.ctypes.data, faces.ctypes.data, len(tri), weld.ctypes.data,
            moving.ctypes.data, xyz.ctypes.data, len(xyz), len(base), n, 0, dest.ctypes.data)
    return out


def contact_summary(counters, names):
    result = {}
    for a, b in zip(*np.nonzero(counters[..., 0].sum(axis=0))):
        rest = counters[0, a, b]
        data = counters[1:, a, b]
        result[f'{names[a]} / {names[b]}'] = dict(
            rest_pairs=int(rest[0]), rest_peak_mm=round(float(rest[1]), 4),
            rest_over_1mm=int(rest[3]), frames=int(np.count_nonzero(data[:, 0])),
            pairs_min=int(data[:, 0].min()), pairs_max=int(data[:, 0].max()),
            frames_over_1mm=int(np.count_nonzero(data[:, 3])),
            pairs_over_1mm_max=int(data[:, 3].max()),
            peak_mm=round(float(data[:, 1].max()), 4),
            peak_frame=int(data[:, 1].argmax()))
    return result


def deformation(rest, triangles, groups, poses, weights, rotations, normals, names):
    """Surface screening against rig-transported rest normals, not a signed volume.

    weights is a sparse V×B skinning matrix. rotations contains F×B×3×3
    global rotations relative to bind, in the same coordinate system as poses.
    """
    tri = np.asarray(triangles)
    vertices = np.unique(tri)
    groups = np.asarray(groups)
    edges = np.sort(tri[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2))
    edges, first = np.unique(edges, axis=0, return_index=True)
    a, b = edges.T
    labels = groups[first // 3]

    def lengths(x):
        return np.linalg.norm(x[a] - x[b], axis=-1)

    def area(x):
        p, q, r = x[tri].transpose(1, 0, 2)
        return np.cross(q-p, r-p)

    ref = lengths(rest)
    rest_area = area(rest)
    if (ref <= 0).any() or len(poses) != len(rotations):
        raise ValueError('Zero-length rest edge or inconsistent timestamps')
    # Exactly coincident vertices with identical authored normals only.
    _, orig, rev = np.unique(np.c_[rest[vertices], normals[vertices]], axis=0,
                             return_index=True, return_inverse=True)
    dup = vertices[orig[rev.ravel()]]
    keep = vertices != dup
    left, right = vertices[keep], dup[keep]
    from scipy.sparse import csr_matrix
    # Average vertex influences per face to transport reference area vectors.
    face_weights = (weights[tri[:, 0]] + weights[tri[:, 1]] + weights[tri[:, 2]]) / 3
    face_weights = csr_matrix(face_weights, dtype='f')
    stable = ref >= .001
    frame_stats = []
    peak = np.zeros(len(ref))
    flags = np.zeros(len(tri), dtype='i')
    previous = None

    def dot(x, y):
        return np.einsum('ij,ij->i', x, y)

    for f, (x, rot) in enumerate(zip(poses, rotations)):
        if not np.isfinite(x).all():
            raise ValueError(f'Nonfinite positions at frame {f}')
        avg = (face_weights @ rot.reshape(-1, 9)).reshape(-1, 3, 3)
        transported = np.einsum('ijk,ik->ij', avg, rest_area)
        normal = area(x)
        reverse = dot(normal, transported) < 0
        flags += reverse
        strain = np.abs(lengths(x)/ref - 1)
        peak = np.maximum(peak, strain)
        seam = np.linalg.norm(x[left] - x[right], axis=-1) * 1000
        frame_stats.append(dict(
            frame=f, inversion_candidates=int(reverse.sum()),
            collapsed=int((dot(normal, normal) <= 1e-24).sum()),
            temporal_normal_turns_gt90=0 if previous is None else int((dot(previous, normal) < 0).sum()),
            max_abs_strain=float(strain.max()), max_abs_strain_ge1mm=float(strain[stable].max(initial=0)),
            p99_abs_strain=float(np.percentile(strain, 99)),
            seam_gap_max_mm=float(seam.max(initial=0)),
            seam_gaps_over_01mm=int((seam > .1).sum())))
        previous = normal
    by_group = {}
    for idx, name in enumerate(names):
        mask = labels == idx
        hit = flags[groups == idx]
        by_group[name] = dict(
            triangles=len(hit), flagged_triangles=int(np.count_nonzero(hit)),
            flagged_face_frames=int(hit.sum()), max_abs_strain=float(peak[mask].max(initial=0)),
            max_abs_strain_ge1mm=float(peak[mask & stable].max(initial=0)))
    return dict(triangles=len(tri), edges=len(edges), edges_ge1mm=int(stable.sum()),
                seam_pairs=len(left), groups=by_group, frames=frame_stats)
