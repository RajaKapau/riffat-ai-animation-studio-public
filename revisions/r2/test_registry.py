import json
from pathlib import Path
import unittest

from secondary import step


class Registry(unittest.TestCase):
    def test_profile_matches_dependencies(self):
        folder = Path(__file__).resolve().parent

        def read(name):
            return json.loads((folder / name).read_text())

        registry = read('registry.json')
        p = read(registry['profiles']['artist_controls/v3'])
        old = read(registry['profiles']['artist_controls/v2'])
        self.assertIsNone(registry['default_override'])
        self.assertIsNone(p['selected_profile'])
        size = p['body_size']
        sizes = read(registry['body_size'][size['scale_version']])
        self.assertEqual(size['target_volume_ratio'], sizes['target_volume_ratio']['9'])
        self.assertEqual(size, old['body_size'])
        for key in ['motion', 'motion_graphics', 'hair_dynamics', 'background']:
            self.assertEqual(p[key], old[key])
        self.assertEqual(p['facial_expression'], dict(old['facial_expression'], preserve='R1_calibrated'))
        for key in ['pitch_mmd', 'height_pmx', 'aspect_ratio']:
            self.assertEqual(p['camera'][key], old['camera'][key])
        for name, key in [('visual', 'comparison'), ('elastic', 'regional_calibration'),
                          ('secondary', 'secondary_calibration')]:
            self.assertEqual(p[key], read(registry[name][p[key]['version']]))
        self.assertEqual(p['calibration']['bullet']['capsule_refit']['shape'],
                         p['regional_calibration']['shape7'])
        for ear in ['ear_L', 'ear_R']:
            keys = ['hz', 'damping_ratio', 'angle_limit_rad']
            first, second = [x['calibration']['appendage'][ear] for x in (old, p)]
            self.assertEqual(step('ear', *(first[k] for k in keys)), tuple(second[k] for k in keys))
