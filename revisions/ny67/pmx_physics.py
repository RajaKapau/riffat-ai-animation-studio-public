"""PMX rigid-body calibration in PMX bind coordinates, Y up.

Requires a trusted local build of physics_bullet.cpp linked to Bullet 3.24.
On Linux with libbullet-dev, build in a private working directory using
g++ -std=c++17 -O3 -fPIC -shared -I/usr/include/bullet physics_bullet.cpp
    -lBulletDynamics -lBulletCollision -lLinearMath -o physics_bullet.so
(as one command). Supply the library's path explicitly.

1. Pass the PMX 2.0 rigid-count byte offset from the model reader to read_tail.
   Only bone-bound type 0/1 bodies and 6DoF spring joints are supported.
2. Pass the returned pair, primary world positions [F,B,3], rotations relative
   to bind [F,B,3,3], and bind heads [B,3] to simulate. Keep unscaled PMX
   coordinates. Set meters_per_unit to the scene import factor, so gravity
   is converted once without rescaling mass, joint limits or damping.
   kinematic_ratios maps externally driven groups to volume ratios. This
   scales proxy dimensions equally and does not feed deformed surfaces back.
3. Use follow_tips with body bone indices (bodies[:,0]) before skinning if
   the rig has weighted descendants without their own rigid body.

Native response preserves PMX mass, damping, spring stiffness and masks.
Linked pairs do not collide. The contact array records negative-distance
samples and maximum depths in PMX units per group pair at output times.
It includes overlapping kinematic proxies and cannot certify mesh clearance.
"""
import ctypes as ct
import struct
from pathlib import Path

import numpy as np


def read_tail(path, offset):
    with Path(path).open('rb') as f:
        header = f.read(17)
        if header[:8] != b'PMX \0\0\0@' or header[8] != 8:
            raise ValueError('only PMX 2.0 is supported')
        fmt = {1: 'b', 2: 'h', 4: 'i'}
        bone, rigid = fmt[header[14]], fmt[header[16]]
        f.seek(offset)

        def count():
            n, = struct.unpack('<i', f.read(4))
            if not 0 <= n <= 1000000:
                raise ValueError('invalid length')
            return n

        def table(spec):
            row = struct.Struct('<'+spec)
            rows = []
            for _ in range(count()):
                for _ in range(2):
                    f.seek(count(), 1)
                rows.append(row.unpack(f.read(row.size)))
            return np.asarray(rows, dtype=float).reshape(-1, 19 if '14f' in spec else 27)

        bodies = table(bone+'BHB14fB')
        joints = table('B'+rigid*2+'24f')
        if f.read(1):
            raise ValueError('unexpected PMX tail')
    return bodies, joints


def calibrate(bodies, joints, n_bones, kinematic_ratios=None):
    b = np.array(bodies, dtype=float, order='C', copy=True)
    j = np.array(joints, dtype=float, order='C', copy=True)
    if (b.shape != (len(b), 19) or j.shape != (len(j), 27) or not len(b)
            or not np.isfinite(b).all() or not np.isfinite(j).all()):
        raise ValueError('invalid PMX physics table')
    for arr, limits in [(b[:, :4], [n_bones, 16, 65536, 3]), (j[:, :3], [1, len(b), len(b)])]:
        if np.any(arr != np.floor(arr)) or np.any(arr < 0) or np.any(arr >= limits):
            raise ValueError('invalid PMX physics reference')
    if (not np.isin(b[:, 18], [0, 1]).all() or np.any(b[:, 4] <= 0)
            or np.any(b[b[:, 3] == 1, 4:7] <= 0) or np.any(b[:, 5] < 0)
            or np.any(b[b[:, 18] == 1, 13] <= 0) or np.any(j[:, 1] == j[:, 2])
            or np.any((b[:, 14:16] < 0) | (b[:, 14:16] > 1))):
        raise ValueError('unsupported PMX physics parameters')
    for group, ratio in (kinematic_ratios or {}).items():
        mask = b[:, 1] == group
        if not mask.any() or not np.isfinite(ratio) or ratio <= 0:
            raise ValueError('missing collider group or invalid volume ratio')
        b[mask, 4:7] *= np.cbrt(ratio)
        b[mask, 18] = 0
    dynamic = b[b[:, 18] != 0, 0]
    if len(set(dynamic)) != len(dynamic):
        raise ValueError('multiple dynamic bodies control one bone')
    return b, j


def simulate(tables, posed, rotations, positions, *, library, fps=30,
             substeps=4, settle=120, meters_per_unit=.08, kinematic_ratios=None):
    """Return posed heads, world delta rotations, and (frame,group,group,count/depth)."""
    xyz = np.asarray(positions, dtype=float)
    heads = np.array(posed, dtype=float, copy=True)
    rot = np.array(rotations, dtype=float, copy=True)
    if (not len(heads) or heads.shape != (len(heads), len(xyz), 3)
            or xyz.shape != (len(xyz), 3) or rot.shape != heads.shape+(3,)
            or not all(np.isfinite(a).all() for a in [xyz, heads, rot])
            or not 0 < fps <= 1000 or not .0001 <= meters_per_unit <= 100
            or type(substeps) is not int or not 1 <= substeps <= 100
            or type(settle) is not int or not 1 <= settle <= 10000):
        raise ValueError('invalid primary pose or clock')
    if not np.allclose(np.linalg.det(rot), 1., atol=1e-5) or not np.allclose(
            rot.swapaxes(-1, -2) @ rot, np.eye(3), atol=1e-5):
        raise ValueError('expected proper rigid rotations')
    b, j = calibrate(*tables, len(xyz), kinematic_ratios)
    ids = b[:, 0].astype(int)
    data = np.empty((len(heads), len(b), 3, 4))
    data[..., :3] = rot[:, ids]
    data[..., 3] = heads[:, ids] - np.einsum('fnij,nj->fni', data[..., :3], xyz[ids])
    contacts = np.zeros((len(heads), 16, 16, 2))
    fn = ct.CDLL(str(Path(library).resolve())).bake
    fn.argtypes = [ct.c_int]*5 + [ct.c_double]*2 + [ct.c_void_p]*4
    fn.restype = None
    fn(len(b), len(j), len(heads), substeps, settle, 1/(fps*substeps), 9.81/meters_per_unit,
       b.ctypes.data, j.ctypes.data, data.ctypes.data, contacts.ctypes.data)
    if not np.isfinite(data).all():
        raise ValueError('unstable rigid simulation')
    active = b[:, 18] != 0
    ids = ids[active]
    rot[:, ids] = data[:, active, :, :3]
    heads[:, ids] = data[..., 3][:, active] + np.einsum('fnij,nj->fni', rot[:, ids], xyz[ids])
    return heads, rot, contacts


def follow_tips(primary, baked, parents, controlled):
    """Carry unbound descendants with their nearest simulated ancestor.

    controlled contains indices of all bones owning a body, including anchors.
    Preserve each descendant's animated transform relative to its driver.
    """
    src_h, src_r = primary
    heads, rot = (v.copy() for v in baked)
    n = heads.shape[1]
    if (len(parents) != n or any(p < -1 or p >= n for p in parents)
            or src_h.shape != heads.shape or src_r.shape != rot.shape):
        raise ValueError('invalid primary hierarchy')
    owners = set(controlled)
    for i in range(n):
        if i in owners:
            continue
        p = parents[i]
        seen = {i}
        while p != -1 and p not in owners:
            if p in seen:
                raise ValueError('cyclic bone hierarchy')
            seen.add(p)
            p = parents[p]
        if p == -1 or (np.array_equal(rot[:, p], src_r[:, p])
                       and np.array_equal(heads[:, p], src_h[:, p])):
            continue
        delta = rot[:, p] @ src_r[:, p].transpose(0, 2, 1)
        rot[:, i] = delta @ src_r[:, i]
        heads[:, i] = heads[:, p] + np.einsum('fij,fj->fi', delta, src_h[:, i]-src_h[:, p])
    return heads, rot
