import unittest,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r54d2'))
from retime import mapping,plan,slerp
from elastic import fields,excite


class LocalTime(unittest.TestCase):
    def test_knots_and_speed(self):
        turns=[[61,77],[194,203],[327,334],[446,457]]
        for beats in (.75,1,1.5):
            knots=plan(turns,30*60/115,beats,range(1,576),575)
            x=np.linspace(1,575,57401)
            y=mapping(x,knots)
            self.assertTrue((np.diff(y)>0).all())
            self.assertEqual((y[0],y[-1]),(1,575))
            for a,b,c,j in knots:
                np.testing.assert_allclose(mapping([a,c,j],knots),[a,b,j])
                self.assertAlmostEqual(c-a,beats*30*60/115)
                for f in (a,c,j):
                    np.testing.assert_allclose(np.diff(mapping([f-1e-6,f,f+1e-6],knots))/1e-6,1,atol=3e-6)

    def test_overlap(self):
        with self.assertRaises(ValueError):
            mapping([0],[[1,10,8,20],[15,18,17,22]])

    def test_no_space(self):
        with self.assertRaises(ValueError):
            plan([[1,8],[12,20]],16,1,[10,20],30)

    def test_slerp(self):
        q=np.array([[1.,0,0,0]])
        np.testing.assert_allclose(slerp(q,-q,np.array([.23])),q)
        out=slerp(q,np.array([[0.,1.,0.,0.]]),np.array([.5]))
        np.testing.assert_allclose(out,[[2**-.5,2**-.5,0,0]])


class Elastic(unittest.TestCase):
    def test_static(self):
        m=np.tile(np.eye(4),(120,1,1))
        c=excite(np.ones((120,3)),m,30,np.zeros(120),4,.7,1)
        np.testing.assert_allclose(c,0,atol=1e-12)

    def test_inertia_and_recovery(self):
        m=np.tile(np.eye(4),(120,1,1))
        x=np.zeros((120,3)); x[5:9,0]=.02
        c=excite(x,m,30,np.zeros(120),4,.7,1)
        self.assertLess(c[5,0],0)
        self.assertGreater(c[10,0],0)
        self.assertTrue(abs(c[-1]).max()<1e-8)
        self.assertGreater(abs(c[:,4]).max(),0)

    def test_anchor(self):
        p=np.random.default_rng(1).uniform([-.11,-.2,1.29],[.11,-.06,1.42],(300,3))
        modes=fields(p,np.ones(len(p)),[.087,.194],[.058,-.145,1.347],.069)
        np.testing.assert_array_equal(modes[:,p[:,1]>=-.087],0)


class RecordedExperiment(unittest.TestCase):
    def test_duration_direction_and_locked_frames(self):
        import json
        ev=Path(__file__).parent/'evidence'
        beats=json.loads((ev/'beats.json').read_text())
        self.assertTrue(114.9<beats['bpm']<115.1)
        self.assertGreater(beats['bass_on_off_ratio'],5)
        windows=json.loads((ev/'maps.json').read_text())
        for tag,target in zip('ABC',[.75,1,1.5]):
            m=windows[tag]
            self.assertEqual([r[:2] for r in m],[[61,77],[194,203],[327,334],[446,457]])
            t=np.arange(1,576)
            mapped=mapping(t,m)
            actual=np.loadtxt(ev/f'timeline-{tag}.csv',delimiter=',',skiprows=1)
            np.testing.assert_allclose(actual[:,1],mapped,atol=1e-6)
            for f in [1,16,61,110,194,240,327,385,446,500,575]:
                self.assertEqual(mapped[f-1],f)
            for n,(a,b,c,j) in enumerate(m):
                self.assertAlmostEqual((c-a)/30/beats['period'],target)
                self.assertEqual(np.sign(actual[int(np.ceil(c))-1,2]-actual[a-1,2]),1 if n==0 else -1)

    def test_native_evidence(self):
        import json
        ev=Path(__file__).parent/'evidence'
        for tag in 'ABCEF':
            m=json.loads((ev/f'{tag}-native.json').read_text())
            self.assertEqual(m.get('camera',m.get('max_camera')),0)
            if tag in 'EF':
                self.assertLess(max(m['prediction_m'],m['other_m']),1e-5)
            else:
                self.assertLess(max(m['end_errors_m']),1e-5)
        for name in ['A-075','B-100','C-150','D3B-Elastic']:
            m=json.loads((ev/(name+'.json')).read_text())
            self.assertEqual(m['decoded'],575)
            self.assertEqual(len(m['offsets']),7)
            self.assertTrue(all(t[1]==0 and t[2]>.97 for t in m['offsets']))
