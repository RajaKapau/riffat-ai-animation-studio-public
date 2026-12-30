"""Synthetic regressions on a rotating triangle and a moving contact."""
import unittest

import numpy as np
from scipy.sparse import csr_matrix

from surface_qc import contact_summary, crossings, deformation


class Audit(unittest.TestCase):
    def test_rotation_and_flip(self):
        v = np.eye(3)
        turn = np.diag([-1., -1., 1.])
        posed = v @ turn
        frames = deformation(v, [[0, 1, 2]], [0], [posed, posed[[1, 0, 2]]],
                             csr_matrix(np.ones((3, 1))), np.array([[turn], [turn]]),
                             v, ['shell'])['frames']
        self.assertEqual([x['inversion_candidates'] for x in frames], [0, 1])
        self.assertEqual(frames[1]['max_abs_strain'], 0)

    def test_invalid_index_before_native_call(self):
        with self.assertRaises(ValueError):
            crossings('unused', np.eye(3), [[0, 1, 3]], [0], [np.eye(3)])

    def test_prior_contacts(self):
        data = np.zeros((3, 2, 2, 4))
        data[0, 0, 1] = (4, 2., 8., 4)
        data[2, 0, 1] = (1, .5, .5, 0)
        report = contact_summary(data, ['a', 'b'])['a / b']
        self.assertEqual(report['rest_pairs'], 4)
        self.assertEqual(report['frames'], 1)
        self.assertEqual(report['peak_frame'], 1)
        self.assertEqual(report['frames_over_1mm'], 0)
