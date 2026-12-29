"""Run with Python and NumPy + SciPy. No character data needed."""
from pathlib import Path
import sys, unittest, json
import numpy as np
here=Path(__file__).resolve().parent
sys.path.append(str(here/'legacy' if (here/'legacy').exists() else here.parent/'r54b'))
from hair import graph, local_motion, invert, stable
from guides import guide_motion, propagate, interpolate
from protect import envelope
from preserve import lattice
from compress import factor
cfg=json.loads((here/'profiles/bentham.json').read_text())

class Dynamics(unittest.TestCase):
    def test_carrier(self):
        P=np.repeat(np.eye(4)[None],8,axis=0)
        P[2:,:2,:2]=[[0,-1],[1,0]]
        P[:,:3,3]=np.arange(8)[:,None]
        base=np.arange(12.).reshape(4,3)
        x=base@P[:,:3,:3].transpose(0,2,1)+P[:,None,:3,3]
        np.testing.assert_allclose(local_motion({'base':base},P,x,[0,1,2,3]),0,atol=1e-6)
        np.testing.assert_allclose(invert(P[:,:3,:3]),np.linalg.inv(P[:,:3,:3]))
        with self.assertRaises(ValueError):invert(np.zeros((2,3,3)))

    def test_drive(self):
        for p in cfg['presets'].values():
            H=np.repeat(np.eye(4)[None],64,axis=0)
            y=guide_motion(H,cfg,p)
            np.testing.assert_allclose(y,0,atol=1.e-7)
            H[10:,0,3]=.05
            z=guide_motion(H,cfg,p)
            np.testing.assert_array_equal(z,guide_motion(H,cfg,p))
            self.assertGreater(abs(z).max(),.01)
            self.assertLess(abs(z[-1]).max(),.02*abs(z).max())
            self.assertFalse(np.allclose(z[:,:,0],z[:,:,-1]))

    def test_gains(self):
        H=np.repeat(np.eye(4)[None],30,axis=0)
        H[10:,0,3]=.05
        p=cfg['presets']['E']
        a=guide_motion(H,cfg,p)
        b=guide_motion(H,dict(cfg,sector_gains=[0]+[1]*15),p)
        np.testing.assert_array_equal(a[:,1:],b[:,1:])
        self.assertLess(abs(b[:,0]).max(),1e-8)
        with self.assertRaises(ValueError):guide_motion(H,dict(cfg,sector_gains=[]),p)

    def test_support(self):
        x=np.array([[0.,0.,0.],[0,1,0],[0,0,1],[0.,0.,0.],[90,0,0],[90,171,0],[80,0,1712]])
        m=graph(dict(base=x,tri=np.array([[0,1,2],[3,4,5],[4,5,6]])),np.arange(len(x)))
        band,fade=envelope(x,575,dict(cfg['shell'],interior_islands=[0]),m)
        np.testing.assert_allclose(band,[0,0,0,0,1,1,0])
        self.assertTrue(0<fade[67]<fade[60]<fade[51]<=1)
        self.assertEqual(stable(575,cfg['stable']).sum(),454)

    def test_seams(self):
        x=np.array([[0.,0.,0.],[0,1,0],[0,0,1],[0.,0.,0.]])
        data=np.random.default_rng(0).normal(size=(5,4,3)).astype('f')
        y=lattice(x,21)(data)
        np.testing.assert_array_equal(y[:,0],y[:,3])
        a=interpolate(data.reshape(1,5,4,3),np.array([0.,2*np.pi]),np.ones(2))
        np.testing.assert_allclose(a[:,0],a[:,1],atol=1e-5)

    def test_fit(self):
        rng=np.random.default_rng(2)
        x=(rng.normal(size=(45,4))@rng.normal(size=(4,72))).astype('f')
        a,b=factor(x,4)
        np.testing.assert_allclose(a@b,x,atol=1e-4)
        self.assertLessEqual(abs(a).max(),1)

    def test_evidence(self):
        q=here/'evidence'
        if not (q/'verified.json').exists():self.skipTest('no release evidence')
        read=lambda t:json.loads((q/(t+'.json')).read_text())
        v=read('verified')
        self.assertTrue(v['static_match'])
        self.assertEqual((v['Blender'],v['files'],v['bones'],v['shape_keys']),('4.3.2',28,688,157))
        self.assertEqual(set(v['actions']),set('ABCDE'))
        self.assertEqual(read('proof')['matches_by_tile'],[0,0,543,0])
        for t in 'ABCDE':
            self.assertEqual(v['actions'][t]['matches'],575)
            self.assertEqual(read(t)['groups']['anchor']['bands_pct'],[100,0,0])
        self.assertEqual(read('collisions')['E']['hair_eye']['pairs'],0)
        self.assertTrue(read('trim')['stress_pair_unchanged'])
        for group in ('central','bangR','bangL','sideL','sideR','rear','lower','mid','tips'):
            self.assertGreater(read('E')['groups'][group]['mean_mm'],read('A')['groups'][group]['mean_mm'])
if __name__=='__main__':unittest.main()
