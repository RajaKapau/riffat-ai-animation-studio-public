from pathlib import Path
import sys, unittest, json
import numpy as np
here=Path(__file__).resolve().parent
sys.path.extend([str(here.parent/name) for name in ['r54d2','r54d3']])
from dynamics import acceleration, settings, inertia, f_parameters, primary_controls
from retime import mapping

class Physics(unittest.TestCase):
    def setUp(self):
        self.m=np.tile(np.eye(4),(180,1,1))
        self.c=np.array([[.05,-.16,.03],[-.05,-.16,.03]])
        self.z=np.zeros((180,2,3))
        self.default=dict(lateral_response=7,forward_backward_response=7,angular_inertia=7)
    def result(self,config=None,observed=None):
        a,b,_=acceleration(self.m,np.zeros(3),self.c,30)
        return inertia(a,b,self.z if observed is None else observed,.069,.012,np.zeros(180),
                       self.default if config is None else config,30)
    def test_legacy(self):
        old=dict(bust_size=7,bust_shape=1,Bounce=4)
        self.assertEqual(primary_controls(old),old)
        np.testing.assert_allclose(f_parameters(settings(old)),[3.45,.64,1.48])
        self.m[80:100,0,3]=.15
        self.assertFalse(self.result(old)[0].any())
        with self.assertRaises(ValueError):settings(dict(damping=0))
    def test_no_forcing(self):
        self.m[:,0,3]=np.arange(len(self.m))*.01
        np.testing.assert_allclose(self.result()[0],0,atol=1e-10)
    def test_bounded_clip(self):
        a,b,_=acceleration(self.m,np.zeros(3),self.c,30,boundary="hold")
        self.assertFalse(a.any() or b.any())
        self.m[:,0,3]=np.arange(len(self.m))*.01
        a,b,_=acceleration(self.m,np.zeros(3),self.c,30,boundary="hold")
        np.testing.assert_allclose(a[8:-8],0,atol=1e-10)
    def test_independent_and_diagonal(self):
        self.m[20:40,0:2,3]=[.08,-.06]
        z=self.result()[0]
        self.assertTrue((abs(z).max((0,1))>.001).all())
        self.assertFalse(self.result(dict(lateral_response=8))[0][:,:,1].any())
        self.assertLess(abs(z[-1]).max(),1e-9)
        self.assertTrue((z[:,0,0]<0).any() and (z[:,0,0]>0).any())
    def test_pure_angular(self):
        from scipy.spatial.transform import Rotation
        self.m[20:40,:3,:3]=Rotation.from_euler('z',.7).as_matrix()
        self.assertGreater(abs(self.result()[0]).max(),.0001)
        self.assertFalse(self.result(dict(self.default,angular_inertia=1))[0].any())
    def test_no_duplicate_force(self):
        self.m[20:40,0,3]=.09
        _,target,params=self.result()
        old=self.z.copy()
        old[:,:,:2]=target
        correction=self.result(observed=old)[0]
        i=np.argmax(abs(target[:,0,0]))
        self.assertLess(abs(correction[i]).max(),1e-9)
    def test_timeline(self):
        maps=json.loads((here.parent/'r54d3/evidence/maps.json').read_text())['B']
        self.assertEqual([r[0] for r in maps],[61,194,327,446])
        for a,b,c,j in maps:
            self.assertAlmostEqual(c-a,1800/114.994,delta=.0001)
            np.testing.assert_allclose(mapping([a,c,j],maps),[a,b,j])
    def test_recorded_native(self):
        qc=json.loads((here/'evidence/qc.json').read_text())
        last=np.zeros(2)
        for k in 'FGHI':
            q=qc[k]
            self.assertLess(max(q['native'].values()),1e-5)
            self.assertEqual(q['native']['camera'],0)
            self.assertEqual(q['vs_B']['inversions'],0)
            self.assertLess(q['vs_F']['volume_pct'],.5)
            xyz=np.array(q['center']['rms'])
            self.assertTrue(np.all(xyz[:2]>last))
            self.assertLess(abs(xyz[2]/qc['F']['center']['rms'][2]-1),.01)
            last=xyz[:2]
