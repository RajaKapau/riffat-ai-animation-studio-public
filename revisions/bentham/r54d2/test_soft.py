import json, unittest
from pathlib import Path
import numpy as np
from soft import response, drive, validate, volume, shell, project

class TestField(unittest.TestCase):
    def setUp(self):
        self.profile=json.loads(Path(__file__).with_name('soft_profile.json').read_text())
        self.cfg=self.profile['soft_tissue']
        self.signal=np.random.default_rng(5).normal(0,.01,(90,3))

    def test_recovery(self):
        x=np.zeros((100,3));x[:6]=.01
        lag=response(x,30,5.4,.79)
        self.assertGreater(lag[6,0],.001)
        self.assertLess(abs(lag[-1,0]),1e-10)

    def test_independent(self):
        validate(self.cfg)
        a=drive(self.signal,self.profile,'D',np.zeros(90))
        for field in ['bounce','bust_size','bust_shape']:
            self.cfg[field]=0
        b=drive(self.signal,self.profile,'D',np.zeros(90))
        np.testing.assert_array_equal(a,b)
        self.cfg['softness']=0
        self.assertFalse(drive(self.signal,self.profile,'D',np.zeros(90)).any())

    def test_auto_unresolved(self):
        self.cfg['inertia']='auto'
        with self.assertRaises(ValueError):validate(self.cfg)

    def test_contact(self):
        a=drive(self.signal,self.profile,'D',np.zeros(90))
        b=drive(self.signal,self.profile,'D',np.ones(90))
        self.assertLess(np.linalg.norm(b),np.linalg.norm(a))
        self.assertFalse(drive(self.signal*0,self.profile,'C',np.zeros(90)).any())

    def test_flux(self):
        p=self.signal*5
        a=project(p,p.copy(),np.ones(len(p)),1)
        for side in (1,-1):
            sel=p[:,0]*side>0
            x=p[sel];t=shell(x)
            self.assertLess(abs(volume(x+1e-5*a[sel],t)-volume(x-1e-5*a[sel],t)),1e-11)

if __name__=='__main__':unittest.main()
