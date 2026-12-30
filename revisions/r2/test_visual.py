"""Check comparison isolation and a bounded foreground transform outside Blender."""
import unittest

from visual_studio import load_profile, check_profile


class Studio(unittest.TestCase):
    def test_isolation(self):
        profile = check_profile(load_profile())
        profile['profiles']['B']['surface'] = 'enhanced'
        with self.assertRaises(ValueError):
            check_profile(profile)

    def test_foreground(self):
        profile = load_profile()
        profile['foreground']['curve'][2] = [.18, .002]
        with self.assertRaises(ValueError):
            check_profile(profile)

    def test_material_separation(self):
        values = load_profile()['enhanced']
        self.assertLess(values['fabric']['Satin'], values['silk']['Satin'])
        self.assertLess(values['silk']['Metal Reflection'], values['metal']['Metal Reflection'])
        self.assertNotIn('SDF', values['face'])
        self.assertNotIn('Opacity', values['cornea'])
        self.assertNotIn('hidden', values)
