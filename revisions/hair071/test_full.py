"""Asset-free tests for boundary motion, contact counts and the XPBD profile hook."""
import os
from pathlib import Path
import unittest
import numpy as np
from full import settings,configure,law,project,simulate,build,benchmark
from strain import constraints,project_edges
from engine import parameters,controls
from metrics import sample,spans,triangles


def ribbons():
    t=np.repeat(np.linspace(0,1,21),2)
    a=np.stack([np.tile([-.007,.007],21),.08+.04*t,1.72-.36*t],axis=1)
    x=np.vstack((a,a*[1,1,.92]+[.022,0,.138],a+[0,-.1,0]))
    p={'regions':{'tail':[0],'secondary':[1],'scalp':[2]},
       'capsules':[['neck','body',[-.05,.135,1.5],[.05,.135,1.5],.013]]}
    groups=build(x,np.repeat([0,1,2],len(a)),np.tile(t,3),p,n=13)
    for g in groups:
        g['role']=g['kind']
    f=np.array([[k,k+1,k+2] for j in range(3) for k in range(j*42,j*42+40)])
    return x,f,p,groups


class Flex(unittest.TestCase):
    def setUp(self):
        self.x,self.f,self.p,self.g=ribbons()

    def test_versioned(self):
        self.assertEqual(controls({'reference':'compliant_cards_v1','selected_level':7})['intensity'],7)
        with self.assertRaises(ValueError):
            controls({'proximal':5})
        for bad in [0,11,True,3.5]:
            with self.assertRaises(ValueError):
                settings('C1',{'proximal':bad})
        a,b=settings('C2'),settings('C3')
        self.assertEqual({k for k in a if a[k]!=b[k]},{'internal','independence'})

    def test_angular_boundary(self):
        previous=None
        for level in range(1,11):
            p=configure(self.p,settings('C1',{'proximal':level}))
            props,l,t=parameters(self.g,p,True)
            law(self.g,p,props,l,t)
            self.assertEqual(props[0,0,0],0)
            self.assertGreater(l[0,1],0)
            if previous is not None:
                self.assertLess(props[0,1,1],previous[0,1,1])
                self.assertAlmostEqual(props[0,-1,1],previous[0,-1,1],places=3)
            previous=props

    def test_sparse_stations(self):
        u=np.array([0,.15,.3,.5,.75,1])
        w=sample(u)
        np.testing.assert_allclose(w.sum(1),1.)
        np.testing.assert_allclose(w@u,[.1,.25,.5,.75,1.])

    def test_projection(self):
        state=constraints(self.x,self.f,self.g,self.p)
        d=np.zeros((2,len(self.x),3),'f')
        d[1,13,0]=.009
        y=project_edges(d,state)
        self.assertFalse(y[0].any() or y[1,[0,1]].any() or y[1,42:].any())
        self.assertGreater(y[1,13,0],0)
        self.assertLess(y[1,13,0],d[1,13,0])
        with self.assertRaises(ValueError):
            constraints(self.x,np.array([[0,0,2]]),self.g,self.p)

    def test_contacts(self):
        self.assertEqual(spans([1,0,1,1],120)['longest_s'],2/120)
        rows={str(i):dict(static={'eye':3},K={'eye':dict(total=3,new_vs_pose=i%2)}) for i in range(5)}
        c=triangles(rows,'K')['eye']
        self.assertEqual(c['net_peak'],0)
        self.assertEqual(c['samples'],2)

    @unittest.skipUnless(os.environ.get('HAIR_LIB'),'set HAIR_LIB to private PBD build')
    def test_legacy_and_distributed(self):
        lib=Path(os.environ['HAIR_LIB'])
        state=constraints(self.x,self.f,self.g,self.p)
        for hz in (60,120):
            h,b=benchmark(hz,np.array([0,0,1.6]))
            args=(self.g,self.p,h,b,hz,True,lib)
            old=simulate(*args)
            for one,two in zip(old,simulate(*args,profile_law=lambda *a:None)):
                np.testing.assert_array_equal(one,two)
            outputs=[]
            for key in ('C1','C2','C3'):
                p=configure(self.p,settings(key))
                def run():
                    d,t,_=simulate(self.g,p,h,b,hz,True,lib,profile_law=law)
                    return project_edges(project(self.g,d[::hz//30],t[::hz//30],p),state)
                m=run()
                np.testing.assert_array_equal(m,run())
                self.assertFalse(m[:,[0,1,42,43]].any() or m[:,84:].any())
                for j in [4,20,40,46,62,82]:
                    self.assertGreater(np.linalg.norm(m[:,j]),.001)
                outputs.append(m)
            self.assertGreater(np.linalg.norm(outputs[1]),np.linalg.norm(outputs[0]))
            self.assertGreater(np.linalg.norm(outputs[2]-outputs[1]),.01)
