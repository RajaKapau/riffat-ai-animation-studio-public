"""Synthetic checks on overlapping layers and measured carrier-space motion."""
import unittest
import numpy as np
from scipy.spatial.transform import Rotation

from appendage import audit, bend, carrier_space, inertial_modes


class Beam(unittest.TestCase):
    def setUp(self):
        self.x = np.array([[0., 0., 0.], [0., .55, 0.], [0., 1., 0.], [0., 1., 0.]])
        self.p = np.zeros((120, 3))
        self.r = np.broadcast_to(np.eye(3), (120, 3, 3)).copy()

    def solve(self):
        return inertial_modes(self.p, self.r, self.x[0], self.x[2], 30, 2., .55, .4)

    def test_rigid_carrier(self):
        self.p[:, 0] = np.arange(len(self.p))*.01
        np.testing.assert_allclose(self.solve(), 0., atol=1e-10)
        self.r[:] = Rotation.from_euler('z', self.p[:, :1]).as_matrix()
        world = self.x @ self.r.transpose(0, 2, 1) + self.p[:, None]
        local = carrier_space(world, self.p, self.r)
        self.assertEqual(audit(local, [False, True, True, True], 1000., .01)['moving'], 0)

    def test_carrier_excitation_and_decay(self):
        self.p[6:10, 0] = [.01, .05, .08, .1]
        q = self.solve()
        self.assertGreater(q[5, 0, 2], 0.)
        self.assertLess(abs(q[-1]).max(), 1.e-5)
        out = bend(self.x, self.x[0], self.x[2], q)
        np.testing.assert_array_equal(out[:, 0], np.zeros_like(self.p))
        np.testing.assert_array_equal(out[:, 2], out[:, 3])
        self.assertGreater(abs(out[:, 2, 0]).max(), abs(out[:, 1, 0]).max())
        self.assertGreater(abs(out[:, 1, 0]).max(), 0.)
        self.assertGreater(audit(out, [False, True, True, True], 1000., .01)['coverage'], .90)

    def test_rotation_alone_and_invalid_geometry(self):
        self.r[6:] = Rotation.from_euler('z', .2).as_matrix()
        self.assertGreater(abs(self.solve()).max(), 0.)
        with self.assertRaises(ValueError):
            bend(self.x, self.x[0], self.x[0], self.solve())
        with self.assertRaises(ValueError):
            inertial_modes(self.p, self.r, self.x[0], self.x[2], 30, 15., .55, .4)
