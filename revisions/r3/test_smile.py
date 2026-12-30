import json
from pathlib import Path
import unittest

import numpy as np

from smile import cat_smile, finish_expression


class Smile(unittest.TestCase):
    def test_closing_preset_preserves_still_and_extra_tracks(self):
        cfg = json.loads(Path(__file__).with_name('smile.json').read_text())
        target = cfg['target']
        roles = {name: i for i, name in enumerate(target)}
        x = np.random.default_rng(11).random((240, len(target)+1))
        x[:, roles['blink']] = .1
        x[:, roles['smile_lid']] = .3
        y, w = finish_expression(x, roles, target, cfg['start'], cfg['stop'])
        np.testing.assert_array_equal(x[:211], y[:211])
        np.testing.assert_array_equal(x[:, -1], y[:, -1])
        self.assertTrue(np.all(np.diff(w[210:229]) > 0))
        closure = y[:, roles['blink']] + y[:, roles['smile_lid']]
        self.assertTrue(np.all(closure <= 1.))
        np.testing.assert_allclose(closure[228:], 1.)
        for name, value in target.items():
            np.testing.assert_array_equal(y[228:, roles[name]], value)
        self.assertEqual(target['right'], target['left'])

    def test_symmetric_lips_and_local_extent(self):
        p = np.array([[-1, 0, 0], [-.5, 0, 0], [0, 0, 0], [.5, 0, 0],
                      [1, 0, 0], [0, .01, 0], [0, 2, 0], [0, 0, 1], [2, 0, 0]])
        y = cat_smile(p, [0, 0, 0], 1., .16)
        np.testing.assert_allclose(y[:5], y[4::-1])
        np.testing.assert_allclose(y[:, [0, 2]], 0.)
        self.assertGreater(y[2, 1], 0.)
        self.assertLess(y[1, 1], 0.)
        np.testing.assert_allclose(y[5], y[2])
        np.testing.assert_allclose(y[6:], 0.)
        np.testing.assert_allclose(cat_smile(3*p+2, [2]*3, 3., .16), 3*y)

    def test_invalid_controls(self):
        for params in [({}, {'lid': .2}, 0, 1), ({'lid': 0}, {'lid': 1.5}, 0, 1),
                       ({'lid': 0}, {'lid': 1.}, 1, 1)]:
            with self.assertRaises(ValueError):
                finish_expression([[0], [0]], *params)
        with self.assertRaises(ValueError):
            cat_smile([[0, 0, 0]], [0]*3, 0., .1)
