"""Equivalence, handoff and settling for the extended opt-in driver."""
import json
import unittest
from pathlib import Path

import numpy as np
from elastic20 import base, parameters, solve


class Extended(unittest.TestCase):
    def setUp(self):
        self.center = np.array([[-.64, .4, -.55], [.64, .4, -.55]])
        self.bind = np.vstack([c+.35*np.vstack([np.eye(3), -np.eye(3)]) for c in self.center])
        self.shells = [base.ref.hull(self.bind, np.arange(i, i+6)) for i in (0, 6)]
        self.gate = np.ones(12)
        self.gate[[0, 6]] = 0.
        self.layer = np.tile([0., .2, 0., .3, .4, 1.], 2)
        self.x = np.broadcast_to(self.bind, (145, 12, 3))
        self.p = np.zeros((len(self.x), 3))
        self.p[7:14] = [.04, .027, -.023]

    def run_field(self, level, method=solve, ratio=1.5):
        return method(self.x, self.bind, self.p, np.tile(np.eye(3), (len(self.x), 1, 1)),
                      self.center, self.shells, self.center, self.gate, self.layer,
                      dict(elastic_flexibility=level, reference_radius=.6),
                      ratio=ratio, fps=30, shape=6, bounce=None)

    def test_original_range(self):
        for level in range(1, 11):
            old = self.run_field(level, base.solve, 1.4)
            for a, b in zip(old, self.run_field(level, ratio=1.4), strict=True):
                np.testing.assert_array_equal(a, b)

    def test_registry(self):
        table = json.loads(Path(__file__).with_name('levels.json').read_text())
        self.assertEqual(table, {str(i): parameters(i) for i in range(1, 21)})
        for level in (0, True, 15.5, 21):
            with self.assertRaises(ValueError):
                parameters(level)
        for i in range(10, 20):
            a, b = parameters(i), parameters(i+1)
            np.testing.assert_allclose(np.square(b['damping']), b['stiffness'])
            np.testing.assert_allclose(np.subtract(a['stiffness'], b['stiffness']),
                                       [.024, .016, .028], atol=1e-10)
            self.assertGreater(b['transfer']['lag_frames'], a['transfer']['lag_frames'])

    def test_response_and_recovery(self):
        start = base.ref._volumes(self.x, self.center, self.shells)
        runs = {}
        for level in (10, 11, 15, 20):
            size, dyn, _ = self.run_field(level)
            runs[level] = dyn
            np.testing.assert_array_equal((size+dyn)[:, self.gate == 0], 0.)
            np.testing.assert_allclose(base.ref._volumes(self.x+size+dyn, self.center,
                                                        self.shells)/start, 1.50, atol=1e-7)
            self.assertTrue(np.all(np.max(abs(dyn), axis=(0, 1)) > 1e-4))
            self.assertLess(np.max(abs(dyn[-1])), .0001)
        self.assertLess(np.linalg.norm(runs[11]-runs[10]), .15*np.linalg.norm(runs[10]))
        self.assertLess(np.corrcoef(runs[10].ravel(), runs[15].ravel())[0, 1], .999)
        self.p[:] = 0
        np.testing.assert_array_equal(self.run_field(20)[1], 0.)
