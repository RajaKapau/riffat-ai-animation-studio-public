"""Offline checks. With R54C_WORK, repeat the numerical invariants of a private build."""
import os,json,unittest
from pathlib import Path
import numpy as np
from design import configuration,frame,curve
c=configuration()
class Controls(unittest.TestCase):
    def test_profile(self):
        self.assertEqual(set(c['edits']),set('ABCD'))
        for k,e in enumerate(c['events']):
            self.assertEqual((k,k+1),(e['from'],e['to']))
            for cfg in c['edits'].values():
                d=cfg['lengths'][k]
                self.assertTrue(d>2 and d%2)
                self.assertIn(cfg['styles'][k],['split','kite','iris','up','across','tilt'])
                self.assertEqual(len(cfg['spans']),len(c['events'])+1)
    def test_easing(self):
        for key in ['smooth','linear','accelerate']:
            a=[curve(v,key) for v in np.linspace(0,1,201)]
            self.assertTrue((np.diff(a)>0).all())
            self.assertEqual((0.,1.),(a[0],a[-1]))
        with self.assertRaises(ValueError):curve(.1,'random')
    def test_masks(self):
        t={'shot':[0]*575}
        def covers(quad,x,y):
            a=np.array(quad)-[x,y];b=np.roll(a,1,axis=0)
            h=a[:,0]*b[:,1]-b[:,0]*a[:,1]
            return min(h)>=-1e-8 or max(h)<=1e-8
        for k,e in enumerate(c['events']):
            f=e['handles'][1]
            for key,cfg in c['edits'].items():
                h=cfg['lengths'][k]//2
                for pos in [f-h,f+h]:self.assertFalse(frame(c,t,key,pos)[1])
                mid=frame(c,t,key,f)[1]
                self.assertTrue(any(i[0]=='seal3' for i in mid))
                for x in np.linspace(0,1,11):
                    for y in np.linspace(0,1,11):
                        self.assertTrue(any(covers(q,x,y)for name,_,q in mid if not name.startswith(('seal','pin'))),(key,f,x,y))
@unittest.skipUnless(os.getenv('R54C_WORK'),'needs private data')
class Evidence(unittest.TestCase):
    w=Path(os.environ.get('R54C_WORK','.'))
    def test_map(self):
        t=json.loads((self.w/'timeline.json').read_text());x=np.array(t['mapping'])
        self.assertEqual((x[0],x[-1],len(x)),(1,575,575))
        self.assertTrue((np.diff(x)>0).all())
        for k,e in enumerate(c['events']):
            a,b=t['turns']['windows'][k]['exclude'];f=e['handles'][1]
            self.assertFalse(((x>=a)&(x<=b)).any())
            self.assertEqual((x[f-2],x[f-1]),(a-1,b+1))
            self.assertIn(e['beat'],t['music']['beats'])
        self.assertTrue(all(len(z)==575 for z in t['camera'].values()))
    def test_contacts(self):
        masks=[]
        for tag in 'ABCD':
            rows=json.loads((self.w/f'qc/{tag}-layers.json').read_text())
            masks.append(sum(a[0]for a in rows))
            data=np.load(self.w/f'qc/pairs-{tag}.npz')['data']
            self.assertEqual(data.shape,(575,15,15,4))
            if tag=='A':base=data
            else:np.testing.assert_array_equal(base[:,:11,:11],data[:,:11,:11])
        self.assertEqual(masks,[7882,4966,2312,520])
    def test_native(self):
        p=json.loads((self.w/'qc/native.json').read_text())
        self.assertEqual(len(set(p['edit'])),575)
        self.assertEqual(len(p['deps']),28)
        self.assertEqual(p['hair'],'47f6115487598549f112caa633cd01f818b33cd1ac00e0a2206b4d778eeea9f0')
        self.assertEqual(p['fractional_max_mm'],0)
        self.assertEqual(list(p['source'].values()),json.loads((self.w/'qc/native-D.json').read_text())['hashes'])
if __name__=='__main__':unittest.main()
