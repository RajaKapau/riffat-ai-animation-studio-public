"""Pure CPU regression checks for secondary motion. No external assets."""
import unittest

import numpy as np
from scipy.spatial.transform import Rotation

from elastic3d import deform, simulate, volume


class Elastic(unittest.TestCase):
    def setUp(self):
        self.x = np.vstack([np.eye(3), -np.eye(3)])
        self.t = np.array([[0, 1, 2], [1, 3, 2], [3, 4, 2], [4, 0, 2],
                           [1, 0, 5], [3, 1, 5], [4, 3, 5], [0, 4, 5]])
        self.center = self.x[[2]]
        self.p = np.zeros((121, 3))
        self.r = np.repeat(np.eye(3)[None], len(self.p), axis=0)
        self.step = np.clip((np.arange(len(self.p))-8)/10, 0, 1)

    def response(self, **config):
        return simulate(self.p, self.r, 1/30, self.center, config)[:, 0]

    def test_idle_and_coasting(self):
        np.testing.assert_array_equal(self.response(), 0)
        self.p[:, 0] = np.arange(len(self.p)) / 30
        np.testing.assert_allclose(self.response(), 0, atol=1e-12)

    def test_direction_lag_stop_and_settling(self):
        for axis in range(3):
            with self.subTest(axis=axis):
                self.p[:] = 0
                self.p[:, axis] = self.step * 0.25
                result = self.response(coupling=0)
                signal = result[:, axis]
                self.assertLess(signal.min(), -0.01)
                self.assertGreater(signal.max(), 0.01)
                self.assertTrue(8 < signal.argmin() < 18 < signal.argmax() < 26)
                self.assertLess(abs(signal[-1]), 1e-10)
                np.testing.assert_array_equal(np.delete(result, axis, 1), 0)
                self.assertLess(np.max(np.abs(np.diff(signal))), 0.025)

    def test_rotation_lever_arms(self):
        self.r = Rotation.from_euler('x', self.step[:, None] * 0.6).as_matrix()
        response = simulate(self.p, self.r, 1/30, self.x[[2, 5]], {})
        self.assertGreater(abs(response[:, :, 1]).max(), 0.01)
        np.testing.assert_allclose(response[:, 0], -response[:, 1], atol=1e-12)
        np.testing.assert_array_equal(self.response(rotation=0), 0)

    def test_world_basis_and_repeatability(self):
        rng = np.random.default_rng(365)
        self.p[:] = rng.normal(0, 0.1, size=self.p.shape)
        self.r = Rotation.from_euler('y', self.step[:, None]).as_matrix()
        local = self.response()
        np.testing.assert_array_equal(self.response(), local)
        change = Rotation.from_rotvec([0.9, -0.5, 0.3]).as_matrix()
        self.p = self.p @ change.T
        self.r = change @ self.r
        np.testing.assert_allclose(self.response(), local, atol=1e-12)
        self.assertLessEqual(np.linalg.norm(local, axis=1).max(), 0.14 + 1e-12)

    def mesh(self, shifts, **config):
        return deform(self.x, self.t, self.center, np.array(shifts)[:, None],
                      dict(radius=1.8, **config))

    def test_distribution_limits_volume_and_inversion(self):
        shifts = [[0, 0, 0], [0, 0, .12], [-1, .2, -2], [0, 0, 0]]
        y = self.mesh(shifts, max_strain=.08)
        np.testing.assert_array_equal(y, self.mesh(shifts, max_strain=.08))
        np.testing.assert_array_equal(y[0], self.x)
        np.testing.assert_array_equal(y[-1], self.x)
        d = np.linalg.norm(y-self.x, axis=2)
        self.assertTrue(d[1, 2] > d[1, 1] > d[1, 5] == 0)
        self.assertLessEqual(d.max(), .14 + 1e-12)
        self.assertLess(abs(volume(y, self.t) / volume(self.x, self.t) - 1).max(), .001)
        a, b, c = y[:, self.t.T].transpose(1, 0, 2, 3)
        n = np.cross(b-a, c-a)
        self.assertTrue(((n*n[0]).sum(2) > 0).all())
        lengths = np.linalg.norm(b-a, axis=2)
        self.assertLessEqual(abs(lengths/lengths[0]-1).max(), .08)

    def test_plane(self):
        shift = [[0, 0, .12]]
        self.assertGreater(self.mesh(shift)[0, 2, 2], 1.05)
        constrained = self.mesh(shift, planes=[[0, 0, -1, -1.05]])
        self.assertAlmostEqual(constrained[0, 2, 2], 1.05)
        with self.assertRaises(ValueError):
            self.mesh(shift, planes=[[0, 0, -1, -.99]])

    def test_invalid_parameters_and_topology(self):
        for invalid in [dict(mass=0), dict(falloff=1), dict(substeps=0), dict(coupling=1),
                        dict(damping=[1, 0, 1]), dict(rotation=np.nan), dict(typo=1)]:
            with self.subTest(config=invalid), self.assertRaises(ValueError):
                self.response(**invalid)
        self.r[0, 0, 0] = -1
        with self.assertRaises(ValueError):
            self.response()
        self.t = self.t[1:]
        with self.assertRaises(ValueError):
            self.mesh([[0, 0, 0]])

    def test_disconnected_volumes(self):
        with self.assertRaisesRegex(ValueError, 'disconnected'):
            deform(np.vstack([self.x, self.x+4]), np.vstack([self.t, self.t+6]),
                   self.center, np.zeros((1,1,3)), {})


class Integration(unittest.TestCase):
    def test_opt_in(self):
        import json
        from prepare import HERE, prepare
        profile = json.loads((HERE/'capabilities.json').read_text())
        self.assertEqual(prepare(None, profile), (None, {}))
        profile['elastic']['enabled'] = 'false'
        with self.assertRaises(ValueError):
            prepare(None, profile)

    def test_selected_motion(self):
        import json
        from motion_fixture import CENTERS, FPS, HERE, motions
        config = json.loads((HERE/'capabilities.json').read_text())['elastic']['parameters']
        paths = []
        for name, p, r in motions():
            offsets = simulate(p, r, 1/FPS, CENTERS, config)
            self.assertLess(np.linalg.norm(offsets, axis=2).max(), .14, name)
            self.assertLess(abs(offsets[-1]).max(), .001, name)
            if name == 'combined':
                self.assertTrue((abs(offsets).max((0,1)) > .02).all())
            for previous in paths:
                self.assertFalse(np.allclose(offsets, previous), name)
            paths.append(offsets)
