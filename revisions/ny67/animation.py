"""Native Blender armature tracks from world-space PMX samples (rest axes XYZ)."""
import numpy as np
from scipy.spatial.transform import Rotation


def local_tracks(rest, parents, heads, rotations, unit):
    """Convert Y-up motion to Z-up, without baking a global model scale."""
    p = np.asarray(parents)
    n = len(p)
    if unit <= 0 or n != len(rest) or np.any((p < -1) | (p >= n) | (p == np.arange(n))):
        raise ValueError('invalid scale or parent')
    inverse = rotations[:, p].swapaxes(-1, -2).copy()
    inverse[:, p < 0] = np.eye(3)
    offsets = heads[:, p].copy()
    offsets[:, p < 0] = 0
    bind = rest[p].copy()
    bind[p < 0] = 0
    location = (inverse @ (heads-offsets)[..., None])[..., 0] - rest + bind
    basis = (inverse @ rotations)[:, :, [0, 2, 1]][:, :, :, [0, 2, 1]]
    q = Rotation.from_matrix(basis.reshape(-1, 3, 3)).as_quat()
    q = q.reshape(-1, n, 4)[:, :, [3, 0, 1, 2]]
    adjacent = (q[1:]*q[:-1]).sum(-1)
    q[1:] *= np.cumprod(np.where(adjacent < 0, -1., 1.), axis=0)[..., None]
    return location[..., [0, 2, 1]]*unit, q


def retarget(channels, aliases, valid):
    """Resolve a complete set in one pass, including overlapping source names."""
    result = {}
    for source, samples in channels.items():
        name = aliases.get(source, source)
        if name not in valid or name in result:
            raise ValueError(f'invalid or duplicate target {name}')
        result[name] = samples
    return result
