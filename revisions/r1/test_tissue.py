"""Independent, synthetic regressions for the paired regional field."""
import unittest

import numpy as np

from tissue import ref, leg_field, regional, stencil_weights


class Tissue(unittest.TestCase):
    def setUp(self):
        self.cfg = dict(elastic_flexibility=10, reference_radius=.52)
        self.c = np.array([[-.48, 0, 0], [.48, 0, 0]])
        self.bind = np.vstack([q+.2*np.vstack([np.eye(3),-np.eye(3)]) for q in self.c])
        self.shells = [ref.hull(self.bind, np.arange(i, i+6)) for i in (0,6)]
        self.pos = np.zeros((36,3))
        self.rot = np.broadcast_to(np.eye(3), (36,3,3))
        self.g = np.ones(12)
        self.g[[0, 6]] = 0.
        self.x = np.broadcast_to(self.bind, (36,12,3))

    def solve(self, ratio=1., lift=None):
        return regional(self.x, self.bind, self.pos, self.rot, self.c, self.shells,
                        self.c, self.g, self.g*.6, self.cfg,
                        volume_ratio=ratio, fps=30, bounce=lift)

    def test_bounce_off_retains_translation_and_static_size(self):
        a, b = self.solve()
        np.testing.assert_array_equal(a+b, 0)
        self.pos[6:11, 1] = .01
        size, free = self.solve(1.2)
        size2, lifted = self.solve(1.2, 4)
        np.testing.assert_array_equal(size, size2)
        self.assertGreater(np.max(abs(free[...,1])), .0001)
        self.assertGreater(np.max(abs(lifted[...,1])), np.max(abs(free[...,1])))
        for motion in [free, lifted]:
            np.testing.assert_array_equal((size+motion)[:, self.g==0], 0.)
            for shell in self.shells:
                np.testing.assert_allclose(ref.volume(self.x+size+motion, shell) /
                                           ref.volume(self.x,shell),1.2,atol=1e-7)

    def test_pin_and_falloff(self):
        w = stencil_weights(self.bind,self.c,self.g,self.cfg)
        np.testing.assert_array_equal(w[self.g==0], 0.)
        self.assertLessEqual(np.max(w.sum(axis=1)),1.)
        with self.assertRaises(ValueError):
            self.solve(-1.)

    def test_medial_seam_and_both_joints(self):
        bind = np.array([[0.,1.,0.], [1.,2.,0.], [1.,0.,0.], [1.,1.,.6]])
        gate, lag = leg_field(bind,2.,0.,1.,1.,(.1,.9))
        np.testing.assert_array_equal(gate,[0.,0.,0.,1.])
        self.assertGreater(lag[-1],0.)


class ArtistControls(unittest.TestCase):
    def test_pair(self):
        from pathlib import Path
        import json
        from tissue import candidate_options
        profile = json.loads(Path(__file__).with_name('gratia.json').read_text())
        a, b = (candidate_options(profile, name) for name in ('A', 'B'))
        self.assertEqual(a.pop('bounce'), 4)
        self.assertIsNone(b.pop('bounce'))
        self.assertEqual(a, b)
        self.assertEqual(a['volume_ratio'], 1.4)
        self.assertEqual(a['config']['elastic_flexibility'], 10)
        self.assertEqual(profile['calibration']['thigh']['volume_ratio'], 1.)
        self.assertEqual(profile['calibration']['bullet']['kinematic_volume_ratios']['14'], 1.4)
        profile['candidates']['B']['body_size'] = 7
        with self.assertRaises(ValueError):
            candidate_options(profile, 'B')
        profile['body_size']['target_volume_ratio'] = 1.2
        with self.assertRaises(ValueError):
            candidate_options(profile, 'A')
