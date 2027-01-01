import json
import unittest
from pathlib import Path

import numpy as np

from analysis03 import flow_stats
from local03 import probe


class Hair(unittest.TestCase):
    X = np.array([[0, 0, 0], [1, 0, 0], [0, 0, 1]], float)
    T = np.array([[0, 1, 2]])
    UV = X[:, [0, 2]]
    N = np.array([[0, 1, 0]]*3)
    profile = json.loads(Path(__file__).with_name('profiles.json').read_text())

    def test_axes(self):
        for tex, value in [(self.UV, 1), (-self.UV, 1), (self.UV[:, ::-1], 0)]:
            self.assertEqual(flow_stats(self.X, tex, self.T)['v_fraction'], value)

    def test_singular(self):
        with self.assertRaises(ValueError):
            flow_stats(self.X, self.UV*0, self.T)
        stats = flow_stats(self.X, self.UV, np.vstack((self.T, [0, 1, 0])))
        self.assertEqual(stats['skipped'], 1)

    def test_anchor(self):
        trial = probe(self.X, self.N, [0, .5, 0], .0003, .0004)
        np.testing.assert_equal(trial[[0, 2]], self.X[[0, 2]])
        self.assertAlmostEqual(trial[1, 1], .00015)
        self.assertFalse(np.shares_memory(trial, self.X))

    def test_safety(self):
        for w in ([1]*3, [0]*3, [-1, 0, 1], [0, np.nan, 0]):
            with self.assertRaises(ValueError):
                probe(self.X, self.N, w, .1, .2)
        with self.assertRaises(ValueError):
            probe(self.X, self.N, [0, 1, 0], .3, .2)

    def test_experimental(self):
        self.assertEqual(self.profile['default'], 'original')
        b = self.profile['B']
        self.assertTrue(0 < b['secondary'] < .1)
        self.assertLess(b['roughness'] + b['spread'] + .12 +
                        self.profile['C_surface']['roughness_delta'], 1)
        self.assertIn(b['rotation'], self.profile['probes'].values())


if __name__ == '__main__':
    unittest.main()
