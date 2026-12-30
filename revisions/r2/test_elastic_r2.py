"""Synthetic rigid fit, contour, isolation and silent recovery checks."""
import unittest
import numpy as np
from scipy.spatial.transform import Rotation

from elastic_field import ref, solve
from elastic_metrics import lag, split


class FieldTests(unittest.TestCase):
    def setUp(self):
        self.frames = 110
        self.p = np.zeros((self.frames, 3))
        self.r = np.tile(np.eye(3), (self.frames, 1, 1))
        self.c = np.array([[-.64, .4, -.55], [.64, .4, -.55]])
        self.bind = np.vstack([c + .35*np.vstack([np.eye(3), -np.eye(3)])
                               for c in self.c])
        self.shells = [ref.hull(self.bind, np.arange(i, i+6)) for i in (0, 6)]
        self.x = np.broadcast_to(self.bind, (self.frames, 12, 3))
        self.gate = np.ones(12)
        self.gate[[0, 6]] = 0.
        self.layer = np.tile([0., .2, 0., .3, .4, 1.], 2)

    def solve(self, shape=7, elastic=True, bounce=4):
        return solve(self.x, self.bind, self.p, self.r, self.c, self.shells,
                     self.c, self.gate, self.layer,
                     dict(elastic_flexibility=10, reference_radius=.6),
                     fps=30, ratio=1.40, shape=shape, elastic=elastic, bounce=bounce)

    def test_shape_redistribution_and_idle(self):
        a, _, _ = self.solve(shape=5)
        b, dyn, _ = self.solve()
        np.testing.assert_array_equal(dyn, 0.)
        self.assertTrue(np.all((b-a)[:, [1, 7], 2] < 0))
        self.assertTrue(np.all((b-a)[:, [4, 10], 2] > 0))
        middle, _, _ = self.solve(shape=6)
        for idx in [1, 4, 7, 10]:
            self.assertTrue(np.all((middle-a)[:, idx, 2]*(middle-b)[:, idx, 2] < 0))
        np.testing.assert_allclose(ref._volumes(self.x+middle, self.c, self.shells),
                                   1.40*ref._volumes(self.x, self.c, self.shells))
        with self.assertRaises(ValueError):
            self.solve(shape=8)

    def test_impulse_isolation(self):
        self.p[7:14] = [.04, .027, -.023]
        v = self.solve(elastic=False)
        e = self.solve(bounce=None)
        a = self.solve()
        for size, dyn, driver in (v, e, a):
            np.testing.assert_array_equal((size+dyn)[:, self.gate == 0], 0.)
            self.assertGreater(abs(dyn).max(), .001)
            self.assertLess(abs(dyn[-1]).max(), .0001)
            initial = ref._volumes(self.x, self.c, self.shells)
            observed = ref._volumes(self.x+size+dyn, self.c, self.shells)
            np.testing.assert_allclose(observed / initial, 1.40, atol=1e-7)
        np.testing.assert_array_equal(a[0], v[0])
        np.testing.assert_array_equal(a[0], e[0])
        self.assertGreater(abs(a[1][..., 0]).max(), 10*abs(v[1][..., 0]).max())
        self.assertGreater(abs(a[1][..., 1]).max(), abs(e[1][..., 1]).max())
        self.assertGreater(abs(a[1][:, 2]-a[1][:, 5]).max(), .001)

    def test_rotation_and_no_driver(self):
        self.r[10:21] = Rotation.from_rotvec([.018, .02, 0.]).as_matrix()
        _, dyn, _ = self.solve(bounce=None)
        self.assertGreater(abs(dyn).max(), .001)
        _, off, _ = self.solve(bounce=None, elastic=False)
        np.testing.assert_array_equal(off, 0.)

    def test_proper_fit_rejects_reflection(self):
        y = self.x @ Rotation.from_rotvec([.33, .22, -.52]).as_matrix()+.17
        t, r, residual = split(self.x, y)
        np.testing.assert_allclose(residual, 0., atol=1.e-12)
        np.testing.assert_allclose(self.x+t+r+residual, y)
        y[..., 1] *= -1.
        self.assertGreater(abs(split(self.x, y)[2]).max(), .1)

    def test_interlayer_lag(self):
        pulse = np.zeros(60)
        pulse[6:13] = 1.
        self.assertAlmostEqual(lag(pulse, np.roll(pulse, 2))['outward_lag_frames'], 2., places=4)
        self.assertIsNone(lag(pulse, pulse*0.))
