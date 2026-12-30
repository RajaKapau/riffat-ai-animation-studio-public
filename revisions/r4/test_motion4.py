"""Check passive response and separation without any production assets."""
import json
from pathlib import Path
import unittest

import numpy as np
from joins import clearance
from locks import solve, propagate, settings
from cycles_sp import CFG


def read(name):
    return json.loads((Path(__file__).resolve().parent/name).read_text())


class Motion(unittest.TestCase):
    def beam(self, kind, rest=False):
        bind = np.array([[1., 0., 0.], [1., .06, 0.], [1., .5, 0.], [1., 1., 0.],
                         [1.2, .5, 0.], [1.2, .75, 0.]])
        p = np.zeros((170, 3))
        if not rest:
            p[5:, 0] = .14
        x = np.broadcast_to(bind, (len(p), *bind.shape))
        y, rates = solve(kind, x, bind, [0, 0, 0, 0, 1, 1], p,
                         np.tile(np.eye(3), (len(p), 1, 1)), np.zeros(3),
                         bind[0], bind[3], [1.13, .47, .33], 30, 80)
        return y-x, rates

    def test_passive_arc(self):
        y, rates = self.beam('ear')
        self.assertAlmostEqual(rates[0], 1.13*.92**2)
        np.testing.assert_array_equal(y[:, :2], 0.)
        np.testing.assert_allclose(y[-1], 0., atol=1e-4)
        np.testing.assert_array_equal(self.beam('ear', True)[0], 0.)
        self.assertGreater(abs(y[:, 3]).max(), 2*abs(y[:, 2]).max())
        q = np.zeros((30, 8, 3))
        q[2, 0, 0] = 1.
        lagged = propagate(q, 30, settings['ear_transfer_seconds'])
        self.assertGreater(lagged[:, -1, 0].argmax(), lagged[:, 0, 0].argmax())

    def test_groups(self):
        y, rates = self.beam('rear')
        self.assertNotEqual(rates[0], rates[1])
        self.assertGreater(abs(y[:, 4]-y[:, 2]).max(), 1e-4)
        np.testing.assert_allclose(y[:, 0], 0.)
        self.assertLessEqual(self.beam('bangs')[0][:, 3, 2].max(), -.077)

    def test_join(self):
        rest = np.array([[-4., 11., 0.], [4., 11., 0.], [1., 11., 0.], [1., 0., 0.]])
        delta = np.zeros((1, 4, 3))
        delta[:, -1, 0] = -1.
        y = clearance(rest, delta, np.array([1, 1, 0, 0], bool),
                      np.array([0, 0, 0, 1], bool), np.tile(np.eye(3), (1, 2, 1, 1)))
        np.testing.assert_allclose(y[0, :, 0], [.09, -.09, 0., -.32])
        np.testing.assert_allclose(y[0, :, 2], [.24, .24, 0., 0.])

    def test_cycles_contract(self):
        d = read('gratia.json')
        r = read('registry.json')
        self.assertIsNone(r['default_override'])
        self.assertEqual(d['visual_config'], CFG)
        self.assertEqual(d['engine'], 'CYCLES')
        self.assertEqual(d['strand_groups'], settings)
        self.assertFalse(d['vertical_bounce']['enabled'])
        self.assertEqual(d['elastic_controls'], read('levels.json')['15'])
        self.assertEqual(d['body_size']['target_volume_ratio'], 1.5)
        self.assertEqual(d['calibration']['bullet']['kinematic_volume_ratios']['14'], 1.5)
        self.assertEqual(d['body_shape']['selected_level'], 6)
        prev = read('../r3/gratia.json')
        for key in ('motion', 'motion_graphics', 'camera', 'body_shape', 'end_pose',
                    'cloth_dynamics', 'accessory_dynamics', 'thigh_dynamics'):
            self.assertEqual(d[key], prev[key])
        for name in ('rig', 'foundation'):
            path, variant = CFG[name].split('#/')
            self.assertIn(variant, read(path))
