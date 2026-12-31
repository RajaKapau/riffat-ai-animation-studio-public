import json
import os
import unittest
from importlib.util import find_spec
import numpy as np
from engine import CFG, HERE, Fixture, Reduced, drive, extract, poses, bake, old
from constraints import Projected, restore_volume, contact
from bench import metrics


class Contracts(unittest.TestCase):
    def test_grid(self):
        m = Fixture()
        self.assertEqual(len(m.bind),196)
        np.testing.assert_allclose(old.ref._volumes(m.bind[None],m.centers,m.shells),.0004)
        self.assertTrue((m.gate==0).any())
        x = m.bind[None].copy()
        x[:,m.gate>0,1] -= .003
        contact(m,x)
        fixed = restore_volume(m,x)+m.bind
        self.assertGreaterEqual(fixed[:,:,1].min(),m.floor-1e-12)
        np.testing.assert_allclose(old.ref._volumes(fixed,m.centers,m.shells),.0004)

    def test_clock(self):
        for hz in CFG['hz']:
            p,q,s = poses('loop',hz)
            np.testing.assert_allclose(bake(p,hz,s),poses('loop',60)[0][540:720:2],atol=1e-12)
            q[1::2] *= -1
            np.testing.assert_allclose(extract(p,q,hz)[1][:1],np.eye(3)[None])
            p[10] += 1
            with self.assertRaises(ValueError):
                extract(p,q,hz)

    def test_failure_detection(self):
        m = Fixture()
        p,q,_ = poses('rest',60)
        d = np.zeros((len(p),len(m.bind),3))
        d[0,m.ids[0]] = 2*(m.centers[0]-m.bind[m.ids[0]])
        result = metrics(m,d,*extract(p,q,60),60,'rest')
        self.assertGreater(result['inverted'],0)

    @unittest.skipUnless(find_spec('natupy'), 'external NatuPy checkout')
    def test_units(self):
        from natupy import SwayModel
        from scipy.spatial.transform import Rotation
        with self.assertRaises(ValueError):
            SwayModel(401,'none',adult=True)
        for hz in CFG['hz']:
            t = np.arange(hz)/hz
            p = np.zeros((hz,3))
            p[:,0] = t*t
            d = drive(p,np.tile(np.eye(3),(hz,1,1)),hz)
            np.testing.assert_allclose(d[hz//2,:3],[2,-9.80665,0],atol=1e-8)
            rot = Rotation.from_euler('x',(t*t)[:,None]).as_matrix()
            w = drive(p*0,rot,hz)
            np.testing.assert_allclose(w[hz//2,3:],[-1,0,0,-2,0,0],atol=1e-8)

    @unittest.skipUnless(find_spec('natupy') and os.getenv('PHY_LIB'), 'optional native bridge')
    def test_native(self):
        m = Fixture()
        p,q,_ = poses('combined',60)
        args = m,*extract(p[:36],q[:36],60),60
        b = Reduced().solve(*args)
        c = Projected().solve(*args)
        self.assertGreater(abs(c-b).max(),1e-6)
        np.testing.assert_allclose(c[:,m.gate==0],0,atol=1e-12)
        np.testing.assert_allclose(old.ref._volumes(m.bind+c,m.centers,m.shells),.0004)

    def test_evidence(self):
        rows = json.loads((HERE.parents[1]/'validation/phy02.json').read_text())
        self.assertEqual({(r['case'],r['hz'],r['backend']) for r in rows},
                         {(c,h,k) for c in CFG['cases'] for h in CFG['hz'] for k in 'ABC'})
        for row in rows:
            self.assertEqual(row['inverted'],0)
            self.assertLess(row['pin_mm'],1e-8)
            if row['case']=='rest':
                self.assertLess(row['peak_mm'],1e-8)
            if row['case']=='loop':
                self.assertLess(row['cycle_mismatch_mm'],.001)
            if row['backend']=='C':
                self.assertLess(row['strain_pct'],100*CFG['strain_ceiling'])
                self.assertLess(row['vol_error_pct'],1e-5)
                self.assertLess(row['penetration_mm'],1e-9)
