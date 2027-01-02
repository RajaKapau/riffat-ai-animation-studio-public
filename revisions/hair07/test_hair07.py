"""Asset-free double ribbon plus an attached cap. Set HAIR_LIB to exercise native XPBD."""
import os
import unittest
import numpy as np
from drive import benchmark
from engine import build,controls,face_guard,parameters,simulate,transfer,groom_paths
from measure import rigid_residual


def fixture():
    u=np.repeat(np.linspace(0,1,19),2)
    ribbon=np.stack([np.tile([-.01,.01],19),.05+.1*u,1.7-.42*u],axis=1)
    x=np.concatenate([ribbon,ribbon*[1,1,.94]+[.015,0,.1],ribbon+[0,-.1,0]])
    p={'regions':{'tail':[1],'secondary':[2],'scalp':[3]},
       'capsules':[['shoulder','body',[-.07,.105,1.45],[.07,.105,1.45],.018]],
       'face_guard':{'regions':['tail'],'axis_xy':[0,0],'slope':0}}
    labels=np.repeat([1,2,3],len(u))
    return x,labels,np.tile(u,3),p


class Hair(unittest.TestCase):
    def setUp(self):
        self.x,self.ids,self.u,self.p=fixture()
        self.g=build(self.x,self.ids,self.u,self.p)

    def test_levels(self):
        self.assertEqual(controls(dict(reference='compliant_cards_v1',selected_level=7))['intensity'],7)
        for k in controls():
            for level in range(1,11):
                self.assertEqual(controls({k:level})[k],level)
            for bad in (-1,0,11,True,3.5):
                with self.assertRaises(ValueError):
                    controls({k:bad})

    def test_coverage(self):
        with self.assertRaises(ValueError):
            build(self.x,self.ids,self.u,{'regions':{'tail':[1,1,2,3]}})

    def test_interchange(self):
        path=self.g[0]['bind']
        groom=dict(points=np.vstack((path,path+.5)),offsets=np.array([0,9,18]),guides=[1,0])
        g=build(self.x,self.ids,self.u,self.p,groom)
        self.assertTrue(g[0]['external'])
        np.testing.assert_allclose(g[0]['bind'][[0,-1]],path[[0,-1]])
        groom['offsets'][1]=18
        with self.assertRaises(ValueError):
            groom_paths(groom,np.arange(9)/8)

    def test_structure(self):
        pr,load,_=parameters(self.g,self.p,True)
        self.assertTrue(pr[1,1:,5].min()>0)
        self.assertFalse(pr[2,:,0].any())
        self.p['overrides']={'tail':{'intensity':9}}
        other=parameters(self.g,self.p,True)[1]
        self.assertGreater(other[0,-1],load[0,-1])
        np.testing.assert_array_equal(load[1:],other[1:])

    def test_transfer(self):
        d=np.zeros((2,3,9,3))
        d[1,:2,:,1]=-np.linspace(0,.01,9)
        theta=np.zeros(d.shape[:-1])
        theta[1,0]=.1
        raw=transfer(self.g,d,theta,True)
        self.assertFalse(raw[:,self.u<=.05].any())
        m=np.diag([1.,-1.,-1.])
        local=transfer(self.g,d,theta,True,m)
        np.testing.assert_allclose(local@m.T,raw)
        adjust=face_guard(self.g,raw.copy(),self.p)
        self.assertLess(np.linalg.norm(adjust[1,self.ids==1]),np.linalg.norm(raw[1,self.ids==1]))
        np.testing.assert_array_equal(adjust[:,self.ids!=1],raw[:,self.ids!=1])

    @unittest.skipUnless(os.getenv('HAIR_LIB'),'external PBD build required')
    def test_native(self):
        for hz in (60,120):
            h,b=benchmark(hz,np.array([0,0,1.6]))
            for mode in (False,True):
                args=self.g,self.p,h,b,hz,mode,os.environ['HAIR_LIB']
                d,t,q=simulate(*args)
                for a,z in zip((d,t,q),simulate(*args)):
                    np.testing.assert_array_equal(a,z)
                self.assertFalse(d[:,:,0].any() or d[:,2].any())
                self.assertGreater(q[:,1].sum(),0)
                self.assertEqual(bool(t.any()),mode)
                mesh=transfer(self.g,d,t,mode)
                ids=self.g[0]['ids']
                self.assertGreater(rigid_residual(self.x[ids],mesh[:,ids]),1.e-5)
                self.assertLess(abs(mesh).max(),.3)
