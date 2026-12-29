"""Check R5.4A evidence and the two kinds of frame index without loading private media."""
import unittest,json,csv
from pathlib import Path
import numpy as np
from relative import estimate
from impulse_probe import probe
from turns import WINDOWS
root=Path(__file__).resolve().parent/'evidence'
def read(key):return json.loads((root/(key+'.json')).read_text())

class Study(unittest.TestCase):
    def test_frames(self):
        with (root/'reference.csv').open() as fp:rows=list(csv.DictReader(fp))
        self.assertEqual([int(float(r['frame'])) for r in rows],list(range(1,574)))
        for first in (75,328):
            self.assertEqual([int(float(r['horizontal_edge_y'])) for r in rows[first-1:first+5]],[712,680,622,530,391,215])
        for cut in (197,450):self.assertGreater(float(rows[cut-1]['mae_previous']),55)
    def test_sound(self):
        for t,offset,r in read('reference')['alignment_sec_samples_corr']:
            self.assertLess(abs(offset),120)
            self.assertGreater(r,.97)
    def test_motion(self):
        a=read('relative')['pairs']
        self.assertGreater(a['strand']['support'],20)
        self.assertLess(a['strand']['median_error'],1)
        self.assertLess(np.linalg.norm(a['jacket_corner']['delta']),1)
        self.assertAlmostEqual(a['strand']['delta'][0],68,delta=2)
    def test_translation(self):
        a=np.random.default_rng(54).integers(0,255,(180,180),dtype='uint8')
        m,n,e=estimate(a,np.roll(a,(2,4),(0,1)),(30,30,150,150))
        self.assertGreater(n,20)
        np.testing.assert_allclose(m@np.array([90,90,1]),[94,92],atol=.25)
    def test_exclusions(self):
        data=read('turns')
        hidden=set()
        for p,w in zip(data['windows'],WINDOWS,strict=True):
            lo,hi=p['exclude']
            self.assertEqual((lo,hi),(w[1]+1,w[2]-1))
            hidden.update(range(lo,hi+1))
        self.assertEqual(len(hidden),52)
        for p in data['windows']:
            a,b=p['out'],p['incoming']
            self.assertLessEqual(b['output'][0],a['output'][1]+1)
            for segment in [a,b]:
                f,g=segment['source']
                self.assertFalse(hidden.intersection(range(f,g+1)))
                self.assertGreater(segment['mean_speed'],0)
        self.assertEqual(data['frames'],575)
    def test_bake(self):
        d=read('rig')
        self.assertEqual(d['frames'],575)
        self.assertEqual(sum(x['distal_rotates'] for x in d['branches'].values()),8)
        self.assertEqual(probe(),read('impulse'))
    def test_native(self):
        d=read('native')
        self.assertEqual(d['blender'],'4.3.2')
        for v in d['wipe'].values():self.assertTrue(np.all(np.diff(v['blue_at_1_4_7_10_12'])>0))
        a,b,c=d['box_centroid_x_pixels']
        self.assertEqual(a,c)
        self.assertGreater(b,a)
if __name__=='__main__':unittest.main()
