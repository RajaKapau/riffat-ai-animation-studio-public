from pathlib import Path
import json, unittest, tempfile,sys,wave
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here/'scripts'))
import media as m
from run import report,PROFILES,CFG,package

class Final(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d=Path(d.name)
        self.size=(54,96)
        self.key='fixture'
        self.wav=self.d/'a.wav'
        with wave.open(str(self.wav),'w') as w:
            w.setparams((2,2,48000,0,'NONE','none'))
            w.writeframes(np.zeros((16000,2),'<i2').tobytes())
        self.ids=list(range(1,11))
    def add(self,i):
        plate=self.d/'tmp.png'
        a=np.zeros((96,54,4),np.uint16)
        a[12:90,10:35]=[400,21000,i*6000,65535]
        m.cv.imwrite(str(plate),a)
        m.compose(plate,self.d/f'{i:04}.png',np.full((960,540,3),66,'u1'),self.size,self.key)
    def missing(self):
        return m.missing(self.d,self.key,self.size,self.ids)
    def test_resume(self):
        for i in self.ids[:-1]:self.add(i)
        (self.d/'0002.png').write_bytes(b'corrupt')
        (self.d/'0003.sha256').write_text('stale')
        self.assertEqual(self.missing(),[2,3,10])
        before=(self.d/'0001.png').stat().st_mtime_ns
        for i in self.missing():self.add(i)
        self.assertEqual(self.missing(),[])
        self.assertEqual((self.d/'0001.png').stat().st_mtime_ns,before)
        self.assertEqual(m.missing(self.d,'other',self.size,self.ids),self.ids)
    def test_encode(self):
        with self.assertRaises(ValueError):m.encode(self.d,self.key,self.size,10,30,self.wav,False)
        for i in self.ids:self.add(i)
        for hq in (False,True):
            p=m.encode(self.d,self.key,self.size,10,30,self.wav,hq)
            self.assertEqual(m.sha(p),p.with_suffix('.mp4.sha256').read_text().split()[0])
        self.assertFalse(self.missing())
    def test_cost(self):
        r=report([dict(event='ready',init_s=3),dict(event='start',time=4),
                  dict(event='frame',time=7,total_s=3)],[(5,2345,43),(6,5678,90)],2,9)
        self.assertEqual(r['peak_MiB'],5678)
        self.assertEqual(r['estimated_cost'],60/3600)
    def test_package(self):
        (self.d/'SHA256SUMS.txt').write_text('00  a.wav\n')
        with self.assertRaises(ValueError):package(self.d)
        (self.d/'SHA256SUMS.txt').write_text('')
        with self.assertRaises(ValueError):package(self.d)
    def test_profiles(self):
        self.assertEqual([p['samples'] for p in PROFILES.values()],[64,128,256])
        self.assertEqual(CFG['default'],'high')
        self.assertEqual(CFG['devices'],['OPTIX','CUDA'])
        self.assertEqual(CFG['motion']['vertical_bounce'],3)
        self.assertTrue(CFG['look'].startswith('V3'))
        self.assertEqual(CFG['frames'],575)
    def test_native(self):
        q=json.loads((here/'evidence/native.json').read_text())
        self.assertEqual((q['frames'],q['textures'],q['camera']),(575,27,0))
        self.assertLess(q['mesh_m'],1e-5)
        self.assertEqual(len(q['visible_arm']),28)
        self.assertAlmostEqual(q['strain']['peak_pct'],28.608,3)
if __name__=='__main__':unittest.main()
