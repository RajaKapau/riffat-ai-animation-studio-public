"""Sanity checks for local transitions and resampling-free camera shifts."""
import unittest
import numpy as np

from secondary import step, capsule_refit, vertical_reframe


class Secondary(unittest.TestCase):
    def test_calibrated_single_increment(self):
        for name in ('cloth', 'accessory'):
            freq, damping, limit, force = step(name, 1., .4, .2, 1.)
            self.assertTrue(0 < freq < 1 and 0 < damping < .4)
            self.assertGreater(limit, .2)
            self.assertGreater(force, 1)
        np.testing.assert_allclose(step('ear', 1.13, .47, .33), [1.0396, .4465, .3762])
        with self.assertRaises(ValueError):
            step('ear', 1., .4, .2, 1.)

    def test_reframe(self):
        shift = vertical_reframe([[1819, 1821]], [[50]], 21.6, 1920, 15)
        self.assertAlmostEqual(shift, 85*21.6/1920)
        with self.assertRaises(ValueError):
            vertical_reframe([[1700, 1900]], [[30]], 21.6, 1920, 1)

    def test_capsule_translation_and_nonrigid_fit(self):
        args = (np.zeros((1,3)), [1], [2], [[0,1,0]])
        c, r = capsule_refit(*args, lambda x: np.ones_like(x)*.015)
        np.testing.assert_allclose(c,.015)
        np.testing.assert_allclose(r,1.)
        c, r = capsule_refit(*args, lambda x: x*[.15,0,0])
        np.testing.assert_allclose(c,0.,atol=1.e-10)
        np.testing.assert_allclose(r,1.15)
        with self.assertRaises(ValueError):
            capsule_refit(*args, lambda x: x[0])
