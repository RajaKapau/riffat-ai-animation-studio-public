from pathlib import Path
from tempfile import TemporaryDirectory
import shutil
import subprocess
import unittest

import numpy as np
from scipy.spatial.transform import Rotation
from scipy.sparse import csr_matrix

from cache import reduce_motion, unskin
from events import plate, project
from expression import calibrate, gaze_adjustment
from screen import temporal, visibility


class Revision(unittest.TestCase):
    def test_bounded_closure_keeps_timing(self):
        roles = dict(blink=0, smile_lid=1, squint=2, lower_lid=3,
                     surprise=4, right=5, left=6)
        x = np.array([[.7, .6, .5, .2, .2, .8, .4], [0., 0., 0., 0., .2, 0., 0.]])
        y = calibrate(x, roles, {'surprise': 1.2})
        self.assertAlmostEqual(y[0, :2].sum(), 1.)
        self.assertLess(y[0, 5]-y[0, 6], .4)
        self.assertEqual(y[0, 2:5].sum(), 0.)
        self.assertAlmostEqual(y[1, 4], .24)

    def test_bounded_gaze(self):
        r = Rotation.from_rotvec([[0., 0., 0.], [0., .4, 0.]]).as_matrix()
        v = Rotation.from_matrix(gaze_adjustment(r, .64, 8.5)@r).as_rotvec()
        self.assertTrue(0 < np.rad2deg(v[1, 1]) < 8.5)
        np.testing.assert_array_equal(v[0], 0.)

    def test_reconstruction(self):
        x = np.random.default_rng(17).normal(size=(24, 9, 3))
        w = csr_matrix(np.ones((9, 1)))
        rot = Rotation.from_rotvec(x[:, 0]).as_matrix()
        bind = unskin(x, rot[:, None], w)
        compressed = reduce_motion(bind, .0001, 'test', np.arange(9))
        actual = np.einsum('fi,ijk->fjk', compressed['strength'], compressed['delta'])
        np.testing.assert_allclose(actual@rot.swapaxes(1, 2), x, atol=1.e-5)

    def test_event_windows(self):
        track = np.tile([260, 890], (240, 1))
        cues = [0, 150, 156, 184, 202]
        self.assertTrue((plate(100, track, cues)==255).all())
        for f in (8, 151, 163, 190, 216):
            self.assertTrue((plate(f, track, cues)<255).any())
        np.testing.assert_allclose(project([[0, 0, 0]], [0, 0, 0], .06, 20,
                                           [1080, 1920]), [[540, 960]])

    def test_stable_region(self):
        x = np.zeros((3, 10, 10, 3))
        x[1, 1:3] = 10
        m = np.zeros((10, 10), bool)
        m[1:3] = True
        np.testing.assert_allclose(temporal(x, m)['signed_change'], [10, -10])
        with self.assertRaises(ValueError):
            temporal(x, ~np.ones_like(m))

    @unittest.skipUnless(shutil.which('g++'), 'requires a C++17 compiler')
    def test_occlusion(self):
        with TemporaryDirectory() as tmp:
            lib = Path(tmp)/'sight.so'
            subprocess.run(['g++','-fPIC','-std=c++17','-shared',
                            str(Path(__file__).with_name('sight.cpp')), '-o', str(lib)], check=True)
            x = np.array([[-1,-1,0], [1,-1,0], [0,1,0],
                          [-.1,-.3,-.5], [-.1,-.3,.5], [.1,.4,.5],
                          [-2,-2,-1], [2,-2,-1], [0,2,-1]])
            stats = visibility(np.stack([x,x]), np.arange(9).reshape(3,3),
                               [0,1,2], np.arange(9), [True,False,False],
                               [[1,1,0],[1,1,1]], 3., 3., lib)
            np.testing.assert_array_equal(stats[:,0,1,0],[1,1])
            np.testing.assert_array_equal(stats[:,0,1,4],[1,0])
