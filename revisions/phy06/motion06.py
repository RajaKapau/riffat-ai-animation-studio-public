"""Synthetic carrier test. The final two steps approximate walking into a stop."""
import numpy as np
from scipy.spatial.transform import Rotation

HZ = 120
STOP = 5.5
SECONDS = 11


def motion():
    t = np.arange(HZ * SECONDS) / HZ
    p = np.zeros((len(t), 3))
    angles = np.zeros_like(p)

    def phase(start, duration):
        return np.clip((t-start)/duration, 0, 1)

    for axis in (0, 1):
        p[:, axis] = .006 * np.sin(np.pi*phase(.25+axis, .5))**4
    # A continuous turn with nonzero incoming velocity at 2.9 s.
    a = phase(2.25, .65)
    b = phase(3, .65)
    angles[:, 1] = .065 * (a*a*(2-a) - b*b*(3-2*b))
    s = phase(3.5, STOP-3.5)
    stride = 2*np.pi*s
    ease = np.sin(np.pi*s)**2
    p += ease[:, None]*np.stack([.017*np.sin(stride), -.007*np.cos(2*stride),
                                 .006*np.sin(2*stride)], axis=1)
    angles += ease[:, None]*np.stack([.02*np.cos(stride), .055*np.sin(stride),
                                      -.024*np.sin(stride)], axis=1)
    return p, Rotation.from_rotvec(angles).as_matrix()
