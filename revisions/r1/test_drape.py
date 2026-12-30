import unittest
import numpy as np
from scipy.spatial.transform import Rotation
from drape import carrier_mix, distribute, fan, hinge, relative_stats, travel, wrap


class PassiveDrape(unittest.TestCase):
    def test_constant_velocity_and_recovery(self):
        support = np.zeros((160, 3))
        support[:, 0] = np.arange(len(support))
        cfg = dict(hz=1.4, damping=.43, limit=.2, fps=30)
        np.testing.assert_array_equal(travel(support, **cfg), 0.)
        support[10:] = support[10]
        response = travel(support, **cfg)
        self.assertEqual(response[10, 0], 0.)
        self.assertGreater(response[11, 0], 0.)
        self.assertLess(abs(response[-1, 0]), 1.e-5)
        self.assertLess(np.linalg.norm(response, axis=1).max(), .2)

    def test_pinned_and_phase_delayed(self):
        a = np.eye(3)
        x = distribute(a, [0., 1., 1.], [0., 0., 1.5])
        np.testing.assert_array_equal(x[:, 0], 0.)
        np.testing.assert_array_equal(x[:, 1], a)
        np.testing.assert_allclose(x[2, 2], .5*(a[0]+a[1]))
        with self.assertRaises(ValueError):
            distribute(a, [1.], -1)

    def test_remove_rigid_carrier(self):
        origin = np.arange(12).reshape(4, 3)
        rotation = Rotation.from_rotvec(np.eye(4, 3)).as_matrix()
        x = np.eye(3)@rotation.transpose(0, 2, 1)+origin[:, None]
        stats = relative_stats(x, origin, rotation, mm_per_unit=80)
        self.assertEqual(stats['active'], 0)
        np.testing.assert_allclose(hinge(np.array([[0, 0, 0]]), np.zeros(3),
                                          np.eye(3)), 0.)

    def test_nonuniform_panel_support(self):
        a = np.array([[1., .5, -1.]])
        b = np.array([[-1., -.5, -1.]])
        np.testing.assert_allclose(carrier_mix([a, b], [.5, .5]), [[0., 0., -1.]])
        with self.assertRaises(ValueError):
            carrier_mix([a, b], [1., 1.])
        d = fan(a, b, [1., 1., 1., 0.], [0., .5, 1., 1.], 0., .1)
        np.testing.assert_allclose(d[0, :, 0], [1., 0., -1., 0.])
        np.testing.assert_allclose(d[0, :, 2], [-.1, -.1, -.1, 0.])

    def test_no_radius_change_in_pure_swivel(self):
        x = np.array([[0., 0., -2.], [2., 0., 1.]])
        wave = np.full((4, 2, 3), .1)
        d = wrap(x, wave, [2., 1.], lift=0., flare=0.)
        np.testing.assert_allclose(np.linalg.norm((d+x)[0], axis=1),
                                   np.linalg.norm(x, axis=1))
