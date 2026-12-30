import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation

from animation import local_tracks, retarget
from contact import reach, smooth, support_offset


class Integration(unittest.TestCase):
    def test_continuous_child_basis(self):
        rest = np.array([[0., 0., 0.], [1., 0., 0.]])
        turn = Rotation.from_euler('y', np.arange(360)[:, None], degrees=True).as_matrix()
        heads = (turn @ rest.T).transpose(0, 2, 1)
        loc, q = local_tracks(rest, [-1, 0], heads, np.repeat(turn[:, None], 2, 1), .08)
        np.testing.assert_allclose(loc, 0, atol=1.e-7)
        np.testing.assert_allclose(q[:, 1, 0], 1.)
        self.assertTrue(np.all((q[1:]*q[:-1]).sum(-1) > 0))

    def test_aliases_not_sequential_replacements(self):
        self.assertEqual(retarget({'a': 1, 'b': 2}, {'a': 'b', 'b': 'c'}, ['b', 'c']),
                         {'b': 1, 'c': 2})
        with self.assertRaises(ValueError):
            retarget({'a': 1, 'b': 2}, {'a': 'b'}, ['b'])

    def test_two_link(self):
        a, b, c, d = np.array([[0., 0., 0.], [0., 1., 0.], [1., 1., 0.], [1.2, .8, .4]])
        r, s = reach(a, b, c, d)
        np.testing.assert_allclose(a+r@(b-a)+s@(c-b), d)
        with self.assertRaises(ValueError):
            reach(a, b, c, 4*d)
        np.testing.assert_array_equal(smooth([0, 1, 2, 3], 1, 2), [0, 0, 1, 1])

    @unittest.skipUnless(shutil.which('g++'), 'requires a C++17 compiler')
    def test_contact(self):
        with tempfile.TemporaryDirectory() as tmp:
            lib = Path(tmp)/'support.so'
            subprocess.run(['g++', '-std=c++17', '-fPIC', '-shared',
                            str(Path(__file__).with_name('support.cpp')), '-o', str(lib)],
                           check=True)
            tr = np.array([[[0, 0, 1], [1, 0, 2], [0, 1, 1]]])
            self.assertAlmostEqual(support_offset(tr, tr-[0, 0, .2], lib), .2)
            self.assertAlmostEqual(support_offset(tr, tr+[0, 0, .1], lib), -.1)
            with self.assertRaises(ValueError):
                support_offset(tr, tr+3, lib)

    def test_scope_and_version(self):
        import json
        from artist import local_options
        preset = json.loads(Path(__file__).with_name('gratia.json').read_text())
        self.assertEqual(preset['scope'], 'production_002_only')
        opts = local_options(preset)
        self.assertEqual((opts['size'], opts['shape'], opts['bounce']), (7, 5, 3))
        self.assertEqual(opts['config']['elastic_flexibility'], 9)
        preset['body_size']['scale_version'] = 'legacy'
        with self.assertRaises(ValueError):
            local_options(preset)

    def test_lid_mask_preserves_curve_and_source(self):
        from artist import facial_targets
        shape = np.array([[1., -2., 0.], [0., 2., 0.]])
        rule = dict(source='lid', vertical='absolute_up', mask_max_bind_y=0.)
        keys, curves = facial_targets({'lid': [0, .5, 1]}, {'lid': 'base'},
                                      {'base': shape}.__getitem__, shape, rule, 1.)
        np.testing.assert_array_equal(keys[0], [[1, 2, 0], [0, 0, 0]])
        np.testing.assert_array_equal(curves[:, 0], [0, .5, 1])
        self.assertEqual(shape[0, 1], -2.)
