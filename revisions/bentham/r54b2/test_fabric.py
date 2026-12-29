import unittest
from motion import *
from protect import predict

class Fabric(unittest.TestCase):
    def test_still_and_settle(self):
        a=np.zeros((120,2,3))
        for mode in ('chain','hybrid'):
            def run(x):return propagate(x,np.array([2.,3.]),np.array([.55,.64]),.4,5,mode,30)
            self.assertFalse(run(a).any())
            x=a.copy();x[12:15,0,2]=1
            r=run(x)
            self.assertTrue(np.array_equal(r,run(x)))
            self.assertFalse(r[:,1].any())
            self.assertLess(abs(r[-1]).max(),abs(r).max()*.01)
            self.assertGreater(np.argmax(r[:,0,-1,2]),np.argmax(r[:,0,0,2]))
    def test_limits_and_direction(self):
        x=np.array([[-10.,1,2],[1,10,-2]])
        self.assertTrue((norm(limit_vector(x,.4))<=.400001).all())
        self.assertTrue(np.allclose(limit_vector(x,.4),-limit_vector(-x,.4)))
    def test_bone_policy(self):
        g=dict(names=np.array(['root','tail1','tail2']),parent=np.array([-1,0,1]),
               constraints=[0,0,0],locks=np.zeros((3,3)),quaternion=[True]*3,
               weights=np.array([[1,1,1],[2,2,1]]))
        cfg=dict(protected=['hair'],families=dict(test=dict(pattern='tail',mount=None,first=0)))
        _,r=next(classify(g,cfg))
        np.testing.assert_array_equal(r[:,2],[0,1])
        g['constraints'][2]=1
        with self.assertRaises(ValueError):list(classify(g,cfg))
        g['constraints'][2]=0;cfg['protected']=['tail']
        with self.assertRaises(ValueError):list(classify(g,cfg))
    def test_profile(self):
        c=read_cfg()
        self.assertEqual(c['frames'],575)
        for group,p in c['families'].items():
            self.assertGreater(p['damping'],0)
            self.assertEqual(set(p['gain']),set('BCD'))
            self.assertTrue(all(np.diff(p['degrees'])>=0))
    def test_private_plans(self):
        folder=here/'plans'
        if not folder.exists():self.skipTest('run on unpacked private bundle')
        for t in 'BCD':
            q=dict(np.load(folder/(t+'.npz')))
            self.assertEqual(q['rot'].shape,(575,114,4))
            self.assertTrue((norm(q['delta'])<=q['limits']+1e-6).all())
            self.assertTrue(np.allclose(norm(q['rot']),1.,atol=1e-5))
            self.assertNotIn('hair',''.join(q['names']).lower())
            self.assertEqual(len(set(q['ids'])),114)
if __name__=='__main__':unittest.main()
