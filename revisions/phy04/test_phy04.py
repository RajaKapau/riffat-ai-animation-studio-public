"""Independent of production assets. The source benchmark runs outside this suite."""
import json
import unittest
import numpy as np
from fixture import CASES, RATES, HERE, p3, center, envelope, stimulus
from internal import dual, basis, SETTINGS, integrate
from benchmark import geometry, check


class DualScale(unittest.TestCase):
    def setUp(self):
        self.m = p3.prev.Fixture()
        self.g = np.zeros((80,*self.m.bind.shape))
        pulse = np.sin(np.linspace(0,np.pi,16))**4
        self.g[5:21,center(self.m),0] = .002*pulse

    def test_zero_and_pure_translation(self):
        for d in (self.g*0,np.broadcast_to(self.g[:,center(self.m),None],self.g.shape)):
            u,gains = dual(self.m,d,60)
            np.testing.assert_array_equal(u,0)
            self.assertEqual(gains,[0,0])

    def test_identity_and_locality(self):
        original = self.g.copy()
        u,gains = dual(self.m,self.g,60)
        np.testing.assert_array_equal(original,self.g)
        self.assertGreater(gains[0],0)
        np.testing.assert_allclose(u[:,self.m.ids[1]],0,atol=1e-12)
        np.testing.assert_array_equal(u[:,self.m.gate==0],0)
        np.testing.assert_allclose(u.mean(axis=1),0,atol=1e-12)
        np.testing.assert_allclose(u[:5],0,atol=1e-12)
        self.assertGreater(abs(u[30:]).max(),.0001)
        check(geometry(self.m,self.g+u))

    def test_stiffness_and_damping(self):
        phi,eig,force = basis(self.m,0)
        self.assertGreater(eig.min(),0)
        np.testing.assert_allclose(phi.sum(0),0,atol=1e-12)
        self.assertGreater(abs(force).max(),0)
        # Under a constant unit load the analytic long-term displacement is 1/lambda.
        q = integrate(eig[:2],np.ones((600,3)),60,1.83)
        np.testing.assert_allclose(q[-1,:,0],1/eig[:2],rtol=1e-6)

    def test_controls(self):
        u,_ = dual(self.m,self.g,60,dict(SETTINGS,internal_intensity=0))
        np.testing.assert_array_equal(u,0)
        for k,v in [('internal_spread','unknown'),('internal_persistence',0),
                    ('internal_intensity',np.nan),('elastic_flexibility',10)]:
            with self.assertRaises(ValueError):
                dual(self.m,self.g,60,dict(SETTINGS,**{k:v}))

    def test_clock(self):
        for case in CASES:
            for a,b in zip(stimulus(case,60),stimulus(case,120)):
                np.testing.assert_allclose(a,b[::2],atol=1e-12)
        self.assertIsNone(envelope(np.ones((120,3)),60)['settle_s'])

    def test_gate(self):
        d = self.g*0
        ids = self.m.ids[0]
        d[0,ids] = 2*(self.m.centers[0]-self.m.bind[ids])
        row = geometry(self.m,d)
        self.assertGreater(row['inversions'],0)
        with self.assertRaises(ValueError):
            check(row)

    def test_report(self):
        report = json.loads((HERE.parents[1]/'validation/phy04.json').read_text())
        self.assertEqual(SETTINGS,report['controls'])
        self.assertEqual(len(report['trials']),6)
        self.assertEqual({(x['case'],x['hz']) for x in report['trials']},
                         {(c,h) for c in CASES for h in RATES})
        for row in report['trials']:
            for key in 'AB':
                check(row[key])
            for block in row['blocks']:
                self.assertAlmostEqual(block['intensity'],2,delta=.02)
                self.assertGreater(block['extra_s'],1.)
                self.assertLess(block['residual_centroid_mm'],1e-7)
                self.assertGreater(block['residual_after_general_mm'],.1)
                peaks = [r['peak_mm'] for r in block['regions']]
                self.assertGreater(peaks[0],peaks[1])
                self.assertGreater(peaks[1],peaks[-1])
