import os
import unittest
import itertools
import numpy as np
from model import CONFIG, HERE, Coupled, prev, weights, json, archived
from adapter import convert, layer, TO_BLENDER


class Physics(unittest.TestCase):
    def setUp(self):
        self.m = prev.Fixture()

    def test_partition(self):
        c = self.m.bind[:30]
        for name in ('compact','depth','gaussian'):
            w = weights(c,c,name)
            np.testing.assert_allclose(w.sum(1),1)
            self.assertGreaterEqual(w.min(),0)
            self.assertLess(abs(w-weights(c+1e-9,c,name)).max(),1e-6)
        with self.assertRaises(ValueError):
            weights(c+1,c,'compact')

    def test_coupled_impulse(self):
        m = self.m
        target = np.zeros((90,*m.bind.shape))
        target[:4,48,1] = .001
        delta = Coupled().integrate(m,target,60,xpbd=False,volume=False)
        self.assertGreater(abs(delta[:,50]).max(),1e-7)
        self.assertLess(abs(delta[-1]).max(),1e-6)
        np.testing.assert_array_equal(delta[:,m.ids[1]],0)
        np.testing.assert_array_equal(delta[:,m.gate==0],0)

    def test_bad_inputs(self):
        for key,value in [('volume_ml',450),('condition','unknown')]:
            with self.assertRaises(ValueError):
                Coupled(dict(CONFIG,**{key:value}))
        with self.assertRaises(ValueError):
            Coupled(dict(CONFIG,shear_N_m=-1)).integrate(
                self.m,np.zeros((5,*self.m.bind.shape)),120,xpbd=False)

    @unittest.skipUnless(os.getenv('PHY_LIB'),'optional pinned XPBD library')
    def test_projection(self):
        m = self.m
        goal = np.zeros((12,*m.bind.shape))
        goal[3:,48,0] = .003
        x = Coupled().integrate(m,goal,120)
        y = Coupled().integrate(m,goal,120,xpbd=False)
        self.assertGreater(abs(x-y).max(),1e-8)
        np.testing.assert_array_equal(x[:,m.gate==0],0)
        np.testing.assert_allclose(prev.old.ref._volumes(m.bind+x,m.centers,m.shells),.0004)

    def test_blender_basis(self):
        a = np.tile(np.eye(4),(6,1,1))
        a[:,:3,3] = np.array([1.,2.,3.])@TO_BLENDER.T
        p,r = convert(a,120)
        np.testing.assert_allclose(p[0],[1.,2.,3.])
        np.testing.assert_allclose(r[0],np.eye(3))
        a[0,0,0] = 2
        with self.assertRaises(ValueError):
            convert(a,120)

    def test_cloth(self):
        m = self.m
        d = np.zeros((4,*m.bind.shape))
        d[2:,48,2] = -.004
        ids,faces,s,outer,hits,seam = layer(m,d)
        gap = (m.bind[ids]+d[:,ids]-s-outer)[:,:,2]
        self.assertGreater(hits,0)
        self.assertGreaterEqual(gap.min(),.0008-1e-12)
        np.testing.assert_allclose(gap[:,seam],.0015)


class Evidence(unittest.TestCase):
    data = json.loads((HERE.parents[1]/'validation/phy03.json').read_text())

    def test_evidence(self):
        rows = self.data['benchmark']
        self.assertEqual(self.data['config'],CONFIG)
        self.assertEqual(len(rows),48)
        self.assertEqual({(r['backend'],r['hz'],r['case']) for r in rows},
                         set(itertools.product('ABC',[60,120],prev.CFG['cases'])))
        for r in rows:
            self.assertEqual(r['inverted'],0)
            self.assertLess(r['pin_mm'],1e-8)
            self.assertLess(r['strain_pct'],41)
            self.assertLess(r['vol_error_pct'],1e-5)
            self.assertLess(r['penetration_mm'],1e-8)
            if r['case']=='rest':
                self.assertLess(r['peak_mm'],1e-8)
            if r['backend']=='A':
                self.assertEqual(r['peak_mm'],archived(r['case'],r['hz'])['peak_mm'])
            if r['case']=='loop' and r['backend']=='C':
                self.assertGreater(min(r['peak_shift_frames_30fps']),0)
                self.assertLess(r['cycle_mismatch_mm'],.001)
        result = self.data['blender']['reload']
        self.assertEqual(result['intersections'],0)
        self.assertLess(result['reopen_error_mm'],.001)

    def test_screens(self):
        self.assertEqual(len(self.data['calibration']),12)
        self.assertEqual(len(self.data['mapping']),6)
        self.assertEqual({(r['xpbd'],r['volume']) for r in self.data['ablation']},
                         set(itertools.product((True,False),repeat=2)))
