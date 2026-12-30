"""Asset-free tests for native secondary motion calibration and recovery."""
import unittest
import numpy as np

from pmx_physics import calibrate, follow_tips, simulate


class PMXCalibration(unittest.TestCase):
    def setUp(self):
        self.b = np.zeros((2, 19))
        self.b[:, 0] = [0, 1]
        self.b[:, 1] = [1, 2]
        self.b[:, 4] = 1
        self.b[:, 13] = .5
        self.b[:, 18] = 1
        self.j = np.zeros((1, 27))
        self.j[:, 2] = 1

    def test_driver_preserves_other_bodies_and_source(self):
        b, j = calibrate(self.b, self.j, 2, {2: 1.20})
        np.testing.assert_array_equal(b[0], self.b[0])
        np.testing.assert_array_equal(j, self.j)
        self.assertEqual(self.b[1, 18], 1)
        self.assertEqual(b[1, 18], 0)
        self.assertAlmostEqual(b[1, 4]**3, 1.20)

    def test_ambiguous_driver(self):
        self.b[:, 0] = 0
        with self.assertRaises(ValueError):
            calibrate(self.b, self.j, 2)

    def test_invalid_joint_index(self):
        self.j[0, 2] = 2
        with self.assertRaises(ValueError):
            calibrate(self.b, self.j, 2)

    def test_invalid_pose_before_native_call(self):
        with self.assertRaisesRegex(ValueError, 'proper rigid'):
            simulate((self.b, self.j), np.zeros((1, 2, 3)), np.zeros((1, 2, 3, 3)),
                     np.zeros((2, 3)), library='unused')

    def test_animated_tips_respect_next_anchor(self):
        x = np.array([[[0., 0, 0], [1., 0, 0], [2., 1, 0], [3., 0, 0]]])
        r = np.tile(np.eye(3), (1, 4, 1, 1))
        y, q = x.copy(), r.copy()
        y[0, 0] = [1., 0, 0]
        q[0, 0] = [[0., -1, 0], [1., 0, 0], [0., 0, 1]]
        h, m = follow_tips((x, r), (y, q), [-1, 0, 1, 2], [0, 3])
        np.testing.assert_allclose(h[0, 2], [0., 2, 0])
        np.testing.assert_allclose(m[0, 1], q[0, 0])
        np.testing.assert_array_equal(h[0, 3], x[0, 3])
