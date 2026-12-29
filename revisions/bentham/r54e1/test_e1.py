import sys,unittest,json
import numpy as np
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.extend([str(here.parent/x) for x in ('r54d2','r54d3','r54d4','r53')])
from physics import level
from bounce import gain
from graphics import composite,heart
from score import score

class Checks(unittest.TestCase):
    def test_calibration(self):
        u=np.linspace(-1,1,2001)
        for k in (3,3.5,4):
            np.testing.assert_allclose(gain(u,k),level(np.stack([u]*3,1),k,[1.95,2.,2.52])[:,2])
            self.assertEqual(gain(0.,k),0)
        self.assertTrue(np.all(abs(gain(u,3.5))<=abs(gain(u,4))))
        self.assertTrue(np.all(abs(gain(u,3.5))>=abs(gain(u,3))))
        self.assertFalse(np.allclose(gain(u,3),gain(u,4)*2/3))
    def test_music(self):
        v=here.parent/'r54d3/evidence'
        b=np.genfromtxt(v/'beats.csv',names=True,delimiter=',')
        maps=json.loads((v/'maps.json').read_text())['B']
        cues=score(b,maps,np.zeros(575),np.ones((575,3)))
        self.assertEqual(cues.shape,(575,7))
        self.assertEqual([s[0] for s in maps],[61,194,327,446])
        for start,_,end,_ in maps:
            self.assertAlmostEqual(end-start,1800/114.994,delta=.0001)
            self.assertEqual(cues[start-1,2],0.)
            self.assertGreater(cues[start+7,2],.98)
        for f in b['grid_frame'][1:-1]:
            x=round(f)-1
            self.assertLessEqual(abs(cues[x-2:x+3,1].argmax()-2),1)
    def test_occlusion(self):
        a=np.zeros((960,540,4),'u1')
        a[100:800,100:410]=[244,186,111,255]
        b=composite(np.full(a.shape[:2]+(3,),255,'u1'),a)
        self.assertTrue((b[100:800,100:410]==[111,186,244]).all())
        self.assertTrue((b[0,0]==255).all())
    def test_mesh(self):
        p,t=heart()
        self.assertTrue(np.isfinite(p).all())
        self.assertTrue(np.allclose(p[:,0,:3],p[:,-1,:3]))
        self.assertLess(t.max(),p.shape[0]*p.shape[1])
        self.assertGreater(np.ptp(p[:,:,2]),.9)
    def test_evidence(self):
        q=json.loads((here/'evidence/bounce-qc.json').read_text())
        for family in 'GH':
            a,b=[q[family+k] for k in ('30','35')]
            self.assertLess(a['center']['rms'][2],b['center']['rms'][2])
            for v in (a,b):
                self.assertEqual(v['inversions'],0)
                self.assertEqual(v['new_visible'],[])
                self.assertLess(v['volume_pct'],.05)
                self.assertLess(max(abs(x) for x in v['xyz_delta_rms_mm'][:2]),.01)
                self.assertEqual(v['native_error'][1],0)
