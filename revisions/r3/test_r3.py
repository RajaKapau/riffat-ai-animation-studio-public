"""Guard the paired motion contract and the camera-space ending."""
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np
from scipy.spatial.transform import Rotation

from end_pose import finish_roll
from limestone import limestone, overlay
from plate_guard import guard


def read(name):
    return json.loads((Path(__file__).resolve().parent/name).read_text())


class Revision(unittest.TestCase):
    def test_registry(self):
        r = read('registry.json')
        self.assertIsNone(r['default_override'])
        self.assertIsNone(read(r['extends'])['default_override'])
        d = read(r['profiles']['artist_controls/v4'])
        old = read('../r2/gratia.json')
        for key in ['body_size', 'motion', 'motion_graphics', 'elastic_flexibility',
                    'thigh_dynamics', 'accessory_dynamics', 'cloth_dynamics', 'camera']:
            self.assertEqual(d[key], old[key])
        self.assertEqual(d['body_shape']['selected_level'], 6)
        shape = d['regional_calibration']['shape6']
        self.assertEqual(shape, d['calibration']['bullet']['capsule_refit']['shape'])
        self.assertEqual(shape['amplitude_in_radii'], old['body_shape']['amplitude_in_radii']/2)
        self.assertEqual(d['vertical_bounce']['options'], {'A': 4, 'B': None})
        self.assertIsNone(d['vertical_bounce']['artist_selection'])
        self.assertEqual(d['strand_groups'], read(r['secondary']['strand_groups_r3']))
        self.assertEqual(d['end_pose']['facial'], read(r['secondary']['finish']))
        self.assertEqual(d['visual_config'], read(r['visual'][d['selected_profile']]))
        self.assertEqual(d['rabbit_ear_dynamics']['increment_from_r1'], 2)
        for ear in ['ear_R', 'ear_L']:
            for field, factor in zip(['hz', 'damping_ratio', 'angle_limit_rad'],
                                     d['strand_groups']['ear_r1_multipliers'], strict=True):
                start = read('../r1/gratia.json')['calibration']['appendage'][ear]
                self.assertAlmostEqual(d['calibration']['appendage'][ear][field], start[field]*factor)

    def test_absolute_roll_and_carry(self):
        r = Rotation.from_euler('zyx', np.tile([-.04, .15, -.1], (240, 1))).as_matrix()
        out, turn = finish_roll(r, 210, 227, -10.)
        np.testing.assert_array_equal(out[:211], r[:211])
        np.testing.assert_allclose(np.rad2deg(np.arctan2(out[227:, 1, 0], out[227:, 0, 0])), -10.)
        local = np.array([.1, -.6, -.3])
        np.testing.assert_allclose((turn @ (r @ local)[..., None])[..., 0], out @ local)
        with self.assertRaises(ValueError):
            finish_roll(r, 227, 210, 10.)

    def test_mantle(self):
        v = np.array([[4., 11., 1.], [-4., 11., 1.], [0., 11., 1.],
                      [4., 14., 1.], [4., 11., 1.]])
        x = np.ones((2, len(v), 3))
        cfg = read('gratia.json')['calibration']['plate_guard']
        out = guard(x, v, np.array([1, 1, 1, 1, 0], bool), cfg['bounds'], cfg['retention'])
        np.testing.assert_allclose(out[:, :2], cfg['retention'])
        np.testing.assert_array_equal(out[:, 2:], x[:, 2:])

    def test_festive_preserves_solid_colors(self):
        bg = limestone(80, 45)
        plate = np.full_like(bg, 255)
        plate[:5] = [17, 80, 92]
        result = overlay(bg, plate)
        np.testing.assert_array_equal(result[:5], plate[:5])
        np.testing.assert_array_equal(result[5:], bg[5:])
        np.testing.assert_array_equal(bg, limestone(80, 45))
        with patch('limestone.cv2', None):
            self.assertEqual(limestone(80, 45).shape, bg.shape)
