"""Asset-free checks of the relative_v1 controls on two closed proxies."""
import unittest

import numpy as np
from elastic_relative import hull, layer_profile, relative_motion, vertical, volume, volume_ratio


class Relative(unittest.TestCase):
    def test_version_guard(self):
        self.assertEqual(volume_ratio(7, 5), 1.2)
        self.assertEqual(volume_ratio(5, 5), 1.)
        for args in [(7, 5, 'historical'), (7, 1), (0, 5), (11, 5), (True, 5), (9.0, 5)]:
            with self.assertRaises(ValueError):
                volume_ratio(*args)

    def test_all_owner_defined_volume_ratios(self):
        expected = [.60, .70, .80, .90, 1., 1.10, 1.20, 1.30, 1.40, 1.50]
        for level, ratio in enumerate(expected, 1):
            with self.subTest(level=level):
                self.assertEqual(volume_ratio(level, 5, 'relative_v1'), ratio)
                self.assertAlmostEqual(volume_ratio(level, 5), .5 + .1*level)

    def test_lift_is_not_stacked(self):
        y = np.linspace(-.09, .09, 13)
        np.testing.assert_allclose(vertical(y, 1., 3), y)
        self.assertLess(vertical(np.array(1.), 1., 3), .253)

    def test_lag_and_anchors(self):
        p = np.array([[0., 0., z] for z in (-1., -1.25, -1.5, -2., -3.)])
        freedom, lag = layer_profile(p, [0, 0, -1.], [1, 1, 1], .5, 1., .5, .68)
        np.testing.assert_allclose(freedom, [1, 1, 1, 0, 0])
        np.testing.assert_allclose(lag, [0, .34, .68, .68, .68])

    def test_primary_to_secondary_volume(self):
        centers = np.array([[-.45, 0, 0], [.45, 0, 0]])
        points = np.vstack([c+.22*np.vstack((np.eye(3), -np.eye(3))) for c in centers])
        shells = [hull(points, np.arange(i, i+6)) for i in (0, 6)]
        n = 24
        x = np.tile(points, (n, 1, 1))
        pos = np.zeros((n, 3))
        rotations = np.tile(np.eye(3), (n, 1, 1))
        free = np.ones(len(points))
        free[[5, 11]] = 0.
        def solve(size):
            return relative_motion(x, pos, rotations, centers, shells, free, free*.5,
                                   dict(elastic_flexibility=9, reference_radius=.5),
                                   size=size, shape=5, bounce=3, fps=30)
        size, dyn = solve(5)
        np.testing.assert_array_equal(size+dyn, 0.)
        pos[6:13, 0] = .03
        for level in range(1, 11):
            scale, rest_dyn = solve(level)
            for shell in shells:
                np.testing.assert_allclose(volume(x+scale+rest_dyn, shell)/volume(x, shell),
                                           volume_ratio(level, 5), atol=1.e-7)
        size, dyn = solve(7)
        self.assertGreater(np.abs(dyn).max(), 1.e-4)
        np.testing.assert_array_equal((size+dyn)[:, free == 0], 0.)
        for t in shells:
            np.testing.assert_allclose(volume(x+size+dyn, t)/volume(x, t), 1.2, atol=1.e-7)
