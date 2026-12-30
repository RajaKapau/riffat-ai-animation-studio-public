"""Check seam-safe passive motion, contact margin, and release of the ears."""
import unittest
import numpy as np

from strands import solve, settings


class Strands(unittest.TestCase):
    def setUp(self):
        self.bind = np.array([[0.,0,0], [0,-.5,0], [0,-1,0],
                              [.1,0,0], [.1,-.5,0], [.1,-.7,0], [.1,-.5,0]])
        self.origins = np.zeros((150, 3))
        self.origins[3:7, 0] = [.01, .05, .09, .1]
        self.origins[7:, 0] = .1
        self.pose = np.broadcast_to(self.bind, (150, *self.bind.shape))
        self.rot = np.broadcast_to(np.eye(3), (150, 3, 3))
        self.ids = [0, 0, 0, 1, 1, 1, 1]

    def simulate(self, kind):
        return solve(kind, self.pose, self.bind, self.ids, self.origins, self.rot,
                     np.zeros(3), [0,0,0], [0,-1,0], [1.13,.47,.33], 30, 80)

    def test_independent_stable_groups(self):
        moved, rates = self.simulate('rear')
        self.assertLess(rates[0], rates[1])
        np.testing.assert_allclose(moved[:, [0,3]], self.pose[:, [0,3]], atol=1e-12)
        np.testing.assert_allclose(moved[:, 4], moved[:, 6])
        self.assertGreater(np.max(abs(moved[:, 1, 0]-(moved[:, 4, 0]-.1))), .0001)
        self.assertGreater(np.max(abs(moved[:, 2, 0])), np.max(abs(moved[:, 1, 0])))

    def test_ear_relaxation(self):
        moved, rates = self.simulate('ear')
        self.assertAlmostEqual(rates[0], 1.13*.92**2)
        self.assertEqual(settings['ear_r1_increment'], 2)
        self.assertGreater(np.max(abs(moved[:, 2, 0])), .01)
        np.testing.assert_allclose(moved[-1], self.bind, atol=1.e-4)
        self.origins[:] = 0
        still, _ = self.simulate('ear')
        np.testing.assert_allclose(still, self.pose)

    def test_fringe_margin_and_invalid_labels(self):
        fringe, _ = self.simulate('bangs')
        self.assertLessEqual(np.max(fringe[:, 2, 2]), -settings['fringe_clearance_mm']/80)
        self.ids = self.ids[:-1]
        with self.assertRaises(ValueError):
            self.simulate('bangs')
