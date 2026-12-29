"""Regression checks for the level mapping, independent of preview assets."""
import json
import unittest

import numpy as np

from elastic3d import LEVELS, _settings, deform, simulate
from motion_fixture import CENTERS, FPS, HERE, motions, norm, sphere


class Flexibility(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.v, cls.faces = sphere(10, 20)
        _, cls.p, cls.r = next(m for m in motions() if m[0] == 'combined')

    def evaluate(self, config, scale=1., anchors=None):
        ctrl = simulate(self.p*scale, self.r, 1/FPS, CENTERS*scale, config)
        mesh = deform(self.v*scale, self.faces, CENTERS*scale, ctrl, config, anchors=anchors)
        return ctrl, mesh

    def test_b_is_preserved_and_disabled(self):
        profile = json.loads((HERE/'capabilities.json').read_text())['elastic']
        self.assertIs(profile['enabled'], False)
        self.assertEqual(profile['parameters'], {'elastic_flexibility': 3})
        old = self.evaluate(dict(translation=.28, rotation=.23))
        for actual, expected in zip(self.evaluate(profile['parameters']), old):
            np.testing.assert_array_equal(actual, expected)
        self.assertEqual(_settings({})['translation'], 1.)

    def test_reject_invalid_policies(self):
        for level in (0, -1, 11, 7., '7', True, None):
            with self.assertRaises(ValueError):
                _settings(dict(elastic_flexibility=level))
        for radius in (False, 0, np.nan, -1):
            with self.assertRaises(ValueError):
                _settings(dict(reference_radius=radius))
        for bad in ([0], np.ones(len(self.v)), np.full(len(self.v), -1)):
            with self.assertRaises(ValueError):
                self.evaluate({'elastic_flexibility': 9}, anchors=bad)

    def test_scale_and_pins(self):
        pin = np.clip((self.v[:, 1]+.5)*2, 0, 1)
        policy = dict(elastic_flexibility=10)
        controls, mesh = self.evaluate(policy, anchors=pin)
        small, scaled = self.evaluate(dict(policy, reference_radius=.1), .1, pin)
        np.testing.assert_allclose(small*10, controls, atol=1e-10)
        np.testing.assert_allclose(scaled*10, mesh, atol=1e-10)
        np.testing.assert_array_equal(mesh[:, pin == 1],
                                      np.broadcast_to(self.v[pin == 1], mesh[:, pin == 1].shape))
        self.assertGreater(norm(mesh-self.v).max(), .1)

    def test_progression(self):
        self.assertEqual(set(LEVELS), set(map(str, range(1,11))))
        previous = 0
        for level in range(1, 11):
            _, mesh = self.evaluate(dict(elastic_flexibility=level))
            rms = np.sqrt(np.mean(norm(mesh-self.v)**2))
            self.assertGreater(rms, previous*1.05, level)
            self.assertLess(norm(mesh[-1]-self.v).max(), .001)
            previous = rms

    def test_contact_and_overrides(self):
        config = dict(elastic_flexibility=10, planes=[[0,1,0,-1.01]],
                      max_displacement=.2, max_strain=.15)
        _, mesh = self.evaluate(config)
        self.assertGreaterEqual(mesh[:, :, 1].min(), -1.01-1e-10)
        self.assertLessEqual(norm(mesh-self.v).max(), .2+1e-10)
        a, b, c = mesh[:, self.faces.T].transpose(1, 0, 2, 3)
        self.assertLessEqual(abs(norm(b-a)/norm(b[0]-a[0])-1).max(), .15+1e-10)
        self.assertTrue(((np.cross(b-a, c-a)*a).sum(-1) > 0).all())
