"""Offline tests of profile interfaces and the captured engineering evidence."""
from pathlib import Path
import unittest,json,hashlib
import numpy as np
here=Path(__file__).resolve().parent
ev=here/'evidence'
def read(p):return json.loads(p.read_text())
class E2(unittest.TestCase):
    def test_profiles(self):
        options=read(here/'profiles.json')
        self.assertEqual(list(options),['V1','V2','V3'])
        groups={'skin','eye','hair','costume','environment','lighting'}
        for key in groups:
            self.assertGreater(len({str(p[key]) for p in options.values()}),1)
        for name,p in options.items():
            self.assertEqual(set(p),groups)
            self.assertTrue(0<p['environment']['bounce']<.1)
            self.assertLess(p['environment']['reflect']+p['environment']['bounce'],.6)
            self.assertLess(p['skin']['sss'],.1)
            self.assertLess(p['costume']['metal'],p['costume']['weave'])
            self.assertNotIn('exposure',p)
    def test_inputs(self):
        q=read(ev/'technical.json')
        self.assertEqual(set(q['materials']),set(read(here/'character.json')['roles']))
        self.assertEqual(len(q['textures']),27)
        self.assertEqual(q['view'][:2],['AgX','AgX - High Contrast'])
        self.assertEqual(len(q['lighting']),5)
        self.assertEqual(len(q['visible_arm']),28)
        self.assertAlmostEqual(q['strain'][3]['peak_pct'],28.608,places=2)
        self.assertEqual(q['strain'][3]['arm_visible_cm2'],0)
    def test_replay(self):
        for k in ['Base','V1','V2','V3']:
            data=read(ev/(k+'-replay.json'))
            self.assertEqual(data['count'],575 if k=='V2' else 20)
            self.assertLess(data['mesh_m'],1.e-6)
            self.assertEqual(data['camera'],0)
            self.assertLess(data['color'],1.e-6)
            self.assertEqual(data['dependencies'],29)
    def test_movie(self):
        data=read(ev/'movie.json')
        self.assertEqual(data['decoded'],575)
        self.assertEqual(data['video']['avg_frame_rate'],'30/1')
        self.assertEqual(data['opaque_overlap']+data['alpha_difference'],0)
        self.assertEqual(len(data['audio']),7)
        self.assertTrue(all(i==0 and c>.97 for t,i,c in data['audio']))
    def test_mg(self):
        color=np.loadtxt(ev/'reflection.csv',delimiter=',')
        self.assertEqual(color.shape,(575,6))
        self.assertTrue(np.all((color>0)&(color<=1)))
        self.assertGreater(np.ptp(color[:,0]),.01)
        base=read(here.parent/'r54e1/evidence/videos.json')
        self.assertEqual(base['MG-B']['decoded'],575)
        h=read(ev/'locks.json')
        for name,digest in h.items():
            self.assertEqual(hashlib.sha256((here.parent/name).read_bytes()).hexdigest(),digest)
    def test_screen(self):
        b=read(ev/'benchmark.json')
        for tag in ['Base','V1','V2','V3']:
            self.assertEqual(set(b[tag]['low']),{'16','110','334','351','490','503'})
            self.assertEqual(set(b[tag]['high']),{'16','110','503'})
