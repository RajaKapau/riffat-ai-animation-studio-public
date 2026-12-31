import json
import os
import sys
import tempfile
import unittest
from importlib.util import find_spec
from pathlib import Path
from unittest.mock import patch

import numpy as np
from runner06 import (HERE, HZ, REFERENCE, SECONDS, STOP, check_panel, evaluate,
                      f, main, motion, p3, pre_skin, prepare, qc, skin, solve)

ROOT = HERE.parents[1]


class Integration(unittest.TestCase):
    def test_routing(self):
        args = ['prepare.py', '--elastic-backend', 'dual-scale', '--input', 'source.blend',
                '--verified-sha256', 'a'*64, '--subject', 'verified_adult', 'job']
        with patch('runner06.prepare') as run, patch.object(sys, 'argv', args):
            main()
            self.assertEqual(run.call_args.args[4:], ('dual-scale', {'GMI':8,'IMI':8,'IMA':5}, False))
            args[2] = 'legacy'
            main()
            self.assertEqual(run.call_args.args[4:], ('legacy', None, False))

    def test_source_hash(self):
        with tempfile.TemporaryDirectory() as tmp, patch('runner06.stage') as stage:
            with self.assertRaises(ValueError):
                prepare(Path(tmp)/'out', Path(__file__), '0'*64, 'verified_adult',
                        'dual-scale', REFERENCE)
            stage.assert_not_called()

    def test_presets(self):
        src = dict(bones=np.repeat(np.eye(4)[None], 16, axis=0))
        for backend, levels in [('legacy', REFERENCE), ('dual-scale', dict(REFERENCE, IMA=11)),
                                ('dual-scale', dict(REFERENCE, persistence=3)), ('auto', None)]:
            with self.assertRaises(ValueError):
                solve(src, backend, levels, False, None)

    def test_skinning(self):
        x = np.array([[1.,2.,3.],[.1,-.1,0.]])
        w = np.array([[.2,.8],[.9,.1]])
        m = np.broadcast_to(np.eye(4)[:3], (2,2,3,4)).copy()
        m[1,1] = [[0,-1,0,.015],[1,0,0,.023],[0,0,1,0]]
        base, linear = skin(x, w, m)
        d = np.ones_like(base)*.007
        keys = pre_skin(linear, d)
        np.testing.assert_allclose(skin(x+keys[1], w, m)[0][1], base[1]+d[1])
        np.testing.assert_allclose(base[0], x)
        m[:, :, 2] = 0
        with self.assertRaises(ValueError):
            skin(x,w,m)

    def test_fold(self):
        x = np.eye(3)
        t = np.array([[0,1,2]])
        check_panel(x, x[None], t)
        with self.assertRaises(ValueError):
            check_panel(x, x[None,::-1], t)

    def test_input_clock(self):
        p, r = motion()
        self.assertEqual(len(p), HZ*SECONDS)
        self.assertTrue((np.ptp(p, axis=0)>0).all())
        self.assertGreater(np.linalg.norm(r[348]-r[347]), .0001)
        np.testing.assert_allclose(r[349], r[348])
        np.testing.assert_allclose(p[int(STOP*HZ):], 0, atol=1e-12)

    def test_evidence(self):
        data = json.loads((ROOT/'validation/phy06.json').read_text())
        self.assertEqual(data['character'], 'PENDING')
        self.assertEqual(data['A']['input_sha256'], data['B']['input_sha256'])
        self.assertGreater(data['A']['before_external_contact']['penetration_mm'], 0)
        self.assertEqual(data['B']['profile']['requested'], REFERENCE)
        self.assertFalse(data['B']['profile']['saturated'])
        for row in [data['A'], data['B']]:
            self.assertEqual(row['subject'], 'synthetic_fixture')
            self.assertEqual(row['transfer']['mixed_vertices'], dict(bind=484, cloth=106))
            for proxy in row['proxy'].values():
                qc.check(proxy)
            for patch_row in [*row['transfer']['regions'], row['transfer']['panel']]:
                self.assertEqual(patch_row['inversions'], 0)
                self.assertLessEqual(patch_row['max_strain_pct'], 41)
            self.assertLess(row['tail_mm'], .1)
            self.assertLess(row['step_mm'], 1.)
            self.assertLess(row['bake_step_mm'], 4.)
            self.assertEqual(row['reload']['frames'], 330)
            self.assertEqual(row['reload']['intersections'], 0)
            self.assertLess(row['reload']['pin_mm'], .001)
            self.assertLess(row['reload']['reload_mm'], .001)

    @unittest.skipUnless(find_spec('natupy') and os.getenv('PHY_LIB'), 'optional native bridge')
    def test_approved_reference(self):
        meta = json.loads((ROOT/'validation/phy04.json').read_text())
        target = next(row for row in meta['trials'] if row['case']=='combined' and row['hz']==HZ)
        m = p3.prev.Fixture()
        g = p3.Coupled().solve(m, *f.stimulus('combined', HZ), HZ)
        a, u, _ = evaluate(m, g, HZ, REFERENCE)
        np.testing.assert_array_equal(a, g)
        measured = qc.geometry(m, a+u)
        qc.check(measured)
        for k in ('peak_mm', 'p99_strain_pct', 'max_strain_pct'):
            self.assertAlmostEqual(measured[k], target['B'][k], places=6)
