"""Exercise the post-skin preview without any character assets."""
import unittest

import numpy as np

from elastic3d import volume
from layered import layered_delta
from motion_fixture import sphere


class Layered(unittest.TestCase):
    def setUp(self):
        v, self.shell = sphere(8, 16)
        self.x = np.repeat(v[None], 8, axis=0)
        self.x[:, :, 2] *= np.linspace(1, 1.1, len(self.x))[:, None]
        self.gate = np.clip(.5-v[:, 1], 0, 1)
        self.shift = np.zeros((len(self.x), 1, 3))
        self.shift[1:6, 0] = [.025, -.01, .02]

    def solve(self, **options):
        inputs = dict(local=self.x, faces=self.shell[:-8], proxies=[self.shell],
                      freedom=self.gate, centers=[[0, -.8, 0]], offsets=self.shift,
                      config=dict(elastic_flexibility=8))
        return layered_delta(**dict(inputs, **options))

    def test_open_surface_follows_each_reference_pose(self):
        d = self.solve()
        np.testing.assert_array_equal(d, self.solve())
        np.testing.assert_array_equal(d[:, self.gate == 0], 0)
        np.testing.assert_array_equal(d[[0, -1]], 0)
        self.assertGreater(np.linalg.norm(d, axis=-1).max(), .01)
        np.testing.assert_allclose(volume(self.x+d, self.shell),
                                   volume(self.x, self.shell), rtol=1e-6)

    def test_reject_unsafe_inputs(self):
        for invalid in [dict(freedom=self.gate+1), dict(freedom=self.gate*0),
                        dict(proxies=[self.shell[:-1]]), dict(offsets=self.shift[1:]),
                        dict(config=dict(planes=[[0, 1, 0, 0]]))]:
            with self.assertRaises(ValueError):
                self.solve(**invalid)

    def test_limits_spike(self):
        self.shift[3] *= 20
        d = self.solve(config=dict(elastic_flexibility=9, max_displacement=.04))
        self.assertLessEqual(np.linalg.norm(d, axis=-1).max(), .04)
        self.assertGreater(np.linalg.norm(d[3], axis=-1).max(), .005)
