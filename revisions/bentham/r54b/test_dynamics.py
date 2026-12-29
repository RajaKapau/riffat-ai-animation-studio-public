"""Synthetic tests, without private footage, rig or Blender."""
from pathlib import Path
import unittest,json
import numpy as np
from dynamics import spring,lagged,paths,compose,motion_field,limit_vector
from strain import jacobian,project
from response_qc import lag

class ChainTests(unittest.TestCase):
    def test_order_and_cycle(self):
        self.assertEqual(paths([-1,3,3,0],[1,2,3]),{1:[3,1],2:[3,2],3:[3]})
        with self.assertRaises(ValueError):paths([1,0],[0,1])
    def test_acceleration_and_rest(self):
        m=np.tile(np.eye(4),(90,1,1))
        def field():return motion_field(m,np.eye(3),np.zeros(3),30,.45,1)[0]
        np.testing.assert_allclose(field(),0,atol=1e-10)
        m[:,0,3]=(np.arange(90)/30)**2
        np.testing.assert_allclose(field()[20:65,:,0],-2,atol=1e-8)
        m[:,0,3]=0
        a=np.arange(90)/30
        m[:,0,0]=m[:,1,1]=np.cos(a)
        m[:,0,1]=-np.sin(a)
        m[:,1,0]=np.sin(a)
        self.assertGreater(field()[30,0,0],.9)
    def test_quiet_step_release(self):
        x=np.zeros((120,1,3))
        x[3:13]=1
        def run():return spring(x,[3],[.57],30,10)
        a=run()
        np.testing.assert_array_equal(a,run())
        self.assertFalse(a[:3].any())
        self.assertLess(a.min(),0)
        self.assertLess(np.max(abs(a[55:])),1e-5)
        with self.assertRaises(ValueError):spring(x,[0],[1],30,10)
    def test_phase_and_cap(self):
        x=np.arange(15.).reshape(5,1,3)
        np.testing.assert_array_equal(lagged(x,[.5])[1],x[0]+1.5)
        self.assertLessEqual(np.linalg.norm(limit_vector(x,.35),axis=2).max(),.35000001)
        a=np.random.default_rng(5).normal(size=(90,3))
        self.assertEqual(lag(a,np.roll(a,3,axis=0),np.ones(90,bool),5)['lag'],3)
    def test_sign(self):
        q=np.array([[[1.,0,0,0]],[[-1.,0,0,0]]])
        np.testing.assert_array_equal(compose(q,np.zeros((2,1,3)))[:,:,0],1)
    def test_strain(self):
        g=dict(base=np.array([[1,0,0],[1.,1,0],[0,1,0]]),tri=np.array([[0,1,2]]),
               rest=np.eye(4)[None],weights=np.array([[1,0,1.]]),parent=np.array([-1]))
        ids=np.array([0])
        J=jacobian(g,ids)
        rv=np.array([[[0.,0.,.1]]])
        z=project(g,ids,rv,np.ones((1,1)),np.array([1.]))
        self.assertLess(np.linalg.norm(J@z.ravel()),np.linalg.norm(J@rv.ravel()))
        g['weights']=np.array([[i,0,1.] for i in range(3)])
        np.testing.assert_array_equal(jacobian(g,ids).toarray(),0)
    def test_profile(self):
        cfg=json.loads((Path(__file__).parent/'profiles/bentham.json').read_text())
        self.assertEqual(cfg['baseline'],dict(Bounce=4,bust_shape=1,bust_size=7))
        self.assertEqual(set(cfg['presets']['D']['strain']),set(cfg['families']))
        for fam in cfg['families'].values():
            self.assertGreater(min(fam['hz'],fam['degrees'],fam['damping'],fam['scale']),0)
            self.assertLessEqual(fam['normal'][1],fam['normal'][0])
if __name__=='__main__':unittest.main()
