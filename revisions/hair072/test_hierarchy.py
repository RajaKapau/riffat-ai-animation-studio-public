"""No character, images, or external motion required."""
import os
import unittest
from hierarchy import CFG,profile,hierarchical,modes,tune,regional,parameters,Path,np,solve
from test_full import ribbons
from character import lag,projected
from run import separate
from full import settings,configure,benchmark,simulate,law


class Dynamics(unittest.TestCase):
    def setUp(self):
        self.x,self.faces,self.config,self.g=ribbons()
        self.p=profile(self.config,'C5')
        self.v,self.load,self.tw=parameters(self.g,self.p,True)
        regional(self.g,self.p,self.v,self.load,self.tw)

    def test_backwards(self):
        self.assertEqual(settings('C3'),dict(self.p['controls'],proximal=self.p['proximal']))
        self.assertFalse(CFG['default'])
        self.assertNotIn('controls',self.config)
        for level in range(1,11):
            values={name:level for name in settings('C3')}
            for k in ('C4','C5','C6'):
                p=profile(self.config,k,levels=values)
                self.assertEqual(dict(p['controls'],proximal=p['proximal']),values)
        for invalid in [0,11,2.5,True]:
            with self.assertRaises(ValueError):
                profile(self.config,'C5',levels={'proximal':invalid})
        for bad in [{'common':1.1},{'rate':1},{'mass':0}]:
            with self.assertRaises(ValueError):
                profile(self.config,'C5',bad)

    def test_conservation_of_drive(self):
        force=np.arange(120.).reshape(4,2,5,3)
        mass=np.arange(1.,11).reshape(2,5)
        phi=np.array([1.,.65])[:,None]*np.linspace(0,1,5)
        a,b,c=modes(force,mass,phi)
        np.testing.assert_allclose(a+b+c,force,atol=1e-12)
        for u,v in ((a,b),(a,c),(b,c)):
            np.testing.assert_allclose((u*v*mass[None,:,:,None]).sum((1,2)),0,atol=1e-9)
        np.testing.assert_allclose(tune(a,120,5.,3.,5.,.30),a)
        self.assertTrue(b.any() and c.any())

    def test_rest_and_zero_mix(self):
        f=np.zeros((61,*self.load.shape,3))
        np.testing.assert_array_equal(hierarchical(self.g,self.p,self.v,f,120),f)
        p=profile(self.config,'C5',{'common':0})
        f[:5,:2,1:,0]=1
        np.testing.assert_array_equal(hierarchical(self.g,p,self.v,f,120),f)
        shaped=hierarchical(self.g,self.p,self.v,f,120)
        self.assertTrue(shaped[6:].any())
        self.assertFalse(shaped[:,:,0].any())
        self.assertFalse(shaped[:,2].any())

    def test_projection_and_lag(self):
        d=np.zeros((20,2,3))
        d[7:9,:,0]=.01
        z=projected(np.zeros((2,3)),d,0,.384)
        self.assertAlmostEqual(z['peak_envelope_px'],10)
        self.assertAlmostEqual(lag(d[:,0],np.roll(d[:,0],3,axis=0)),.1)
        self.assertIsNone(lag(d[:,0]*0,d[:,0]))

    def test_separation(self):
        d=np.zeros((5,*self.load.shape,3))
        diff=self.g[1]['bind'][-1]-self.g[0]['bind'][-1]
        d[2,0,-1]=diff*.97
        correction=separate(self.g,self.p,d)
        self.assertFalse(correction[:2].any())
        self.assertFalse(correction[:,:,0].any())
        self.assertFalse(correction[:,2].any())
        self.assertGreater(np.linalg.norm(diff+correction[2,1,-1]-correction[2,0,-1]),
                           np.linalg.norm(diff-d[2,0,-1]))

    @unittest.skipUnless(os.environ.get('HAIR_LIB'),'private native build required')
    def test_native(self):
        lib=Path(os.environ['HAIR_LIB'])
        tracks=benchmark(120,np.array([0.,0.,1.6]))
        base=configure(self.config,settings('C3'))
        old=simulate(self.g,base,*tracks,120,True,lib,profile_law=law)[0]
        results=[]
        for k in ('C4','C5','C6'):
            p=profile(self.config,k)
            d=solve(lib.parent,self.g,p,120,tracks)[0]
            np.testing.assert_array_equal(d,solve(lib.parent,self.g,p,120,tracks)[0])
            self.assertFalse(d[:,:,0].any() or d[:,2].any())
            self.assertTrue(np.isfinite(d).all() and d[:,0,1].any() and d[:,1,1].any())
            self.assertFalse(np.array_equal(d,old))
            results.append(d)
        self.assertGreater(np.linalg.norm(results[1]-results[2]),.01)
        np.testing.assert_array_equal(old,simulate(self.g,base,*tracks,120,True,lib,profile_law=law)[0])
