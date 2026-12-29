"""Asset-free tests of the public pairing contract."""
import unittest
from pathlib import Path

from pairing import PROFILES, ROLES, check, engine
from sp_native import unpack


class Pairing(unittest.TestCase):
    def setUp(self):
        self.data = dict(textures={'BaseMap': str(Path(__file__).resolve())}, scalars={}, colors={})

    def test_dispatch(self):
        self.assertEqual(set(PROFILES), {'A', 'B'})
        self.assertEqual(engine(PROFILES['A']), 'BLENDER_EEVEE')
        self.assertEqual(engine(PROFILES['B']), 'CYCLES')
        for cfg in ({}, dict(PROFILES['A'], shader_variant='enhanced'),
                    dict(PROFILES['B'], motion='other'), dict(PROFILES['A'], render_engine='workbench')):
            with self.assertRaises(ValueError):
                engine(cfg)

    def test_roles(self):
        self.assertEqual(len(ROLES), 8)
        for role in ROLES:
            if role == 'silk':
                with self.assertRaises(ValueError):
                    check(role, self.data, ['UV0'])
                self.data['scalars']['Silk Strength 1'] = .55
            check(role, self.data, ['UV0'])

    def test_require_explicit_maps(self):
        for role, uv in [('unknown', ['UV0']), ('skin', ['UV1'])]:
            with self.assertRaises(ValueError):
                check(role, self.data, uv)
        for textures in ({}, {'ColorTex2': 'fx'}, {'BaseMap': 'relative.png'}):
            with self.assertRaises(ValueError):
                check('fabric', dict(self.data, textures=textures), ['UV0'])

    def test_face_atlas(self):
        self.data['textures']['SDF Shadow Map'] = self.data['textures']['BaseMap']
        with self.assertRaises(ValueError):
            check('face', self.data, ['UV0'])
        check('face', self.data, ['UV0', 'UV1'])

    def test_foreign_archive_rejected_before_import(self):
        with self.assertRaisesRegex(ValueError, 'audited'):
            unpack(__file__, None)
