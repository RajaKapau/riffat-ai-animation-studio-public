"""Offline contract and recorded evidence checks. Use Blender check.py for a live scene."""
import csv
import json
import math
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent

def read(name, folder='evidence'):
    return json.loads((ROOT / folder / (name+'.json')).read_text(encoding='utf-8'))

def rows(name):
    with (ROOT/'evidence'/(name+'.csv')).open(encoding='utf-8') as f:
        return list(csv.DictReader(f))

class TestStudio(unittest.TestCase):
    def test_baseline(self):
        scene = read('bars','profiles')
        self.assertEqual(scene['baseline'], dict(bust_size=7, bust_shape=1, Bounce=4))
        self.assertEqual(scene['source'], '5c78f370fea7214a19884049561c55bcee233cd6ac405b89286ed919794eb1cb')
        self.assertEqual((scene['lighting'],scene['shader'],scene['color']), ('L02','Pearlescent','Moon'))
        self.assertEqual(scene['samples'],128)
        self.assertIn('Iris',scene['cameras'])
        self.assertEqual(scene['mesh'],read('bentham','profiles')['mesh'])

    def test_registry(self):
        lights = read('lights','profiles')
        character = read('bentham','profiles')
        self.assertEqual(len(character['roles']),15)
        self.assertEqual(lights.pop('version'),1)
        self.assertEqual(set(lights),{'L01','L02','L03','L04'})
        self.assertEqual(set(character['profiles']),set(lights))
        self.assertNotIn('Bentham',str(lights))
        for tag, spec in lights.items():
            self.assertGreater(character['profiles'][tag],0)
            names = [entry[0] for entry in spec['lights']]
            self.assertEqual(len(names),len(set(names)))
            self.assertEqual(names.count('Key'),1)
            for _,pos,color,power,w,h in spec['lights']:
                self.assertGreater(math.dist(pos,[0]*3),0)
                self.assertTrue(all(0<=x<=1 for x in color+spec['ground']+spec['sky']))
                self.assertGreater(min(power,w,h),0)
        colors = read('color','profiles')
        self.assertEqual(colors['Moon'], ['AgX','AgX - High Contrast',.18,1.14])
        game = read('silver-palace','profiles')
        self.assertEqual(game['version'],2)
        self.assertEqual(game['channels']['sdf'],[0,1])
        for values in game['presets'].values():
            for key in ('face','skin','hair','cloth','sss','ao'):
                self.assertTrue(0<=values[key]<=1)
            self.assertLessEqual(values['cloth']+.18,1)

    def test_saved_profiles(self):
        hashes = set()
        for tag in ('L01','L02','L03','L04'):
            summary = read('verification' if tag=='L02' else tag)
            self.assertEqual(summary['profile'],tag)
            self.assertEqual(summary['frames'],575 if tag=='L02' else 8)
            self.assertEqual((summary['assets'],summary['bones'],summary['keys']),(28,688,89))
            self.assertAlmostEqual(summary['exposure'],.18)
            self.assertEqual(summary['look'],'AgX - High Contrast')
            hashes.add(summary['lamp_hash'])
        self.assertEqual(len(hashes),4)

    def test_continuity(self):
        seq = rows('temporal')
        self.assertEqual([int(r['frame']) for r in seq],list(range(1,576)))
        for key,(frame,peak) in read('verification')['peak_changes'].items():
            values=[float(r[key]) for r in seq]
            self.assertTrue(all(math.isfinite(v) and v>=0 for v in values))
            changes=[abs(a-b) for a,b in zip(values,values[1:])]
            self.assertEqual(changes.index(max(changes))+2,frame)
            self.assertAlmostEqual(peak,max(changes))

    def test_open_clothing_risk(self):
        data=read('stress')['94']['7']
        self.assertEqual(data['edge'],[18007,18008])
        self.assertEqual(data['over_30'],87)
        self.assertEqual(data['count'],12168)
        self.assertAlmostEqual(read('verification')['f94'][2],data['peak'],places=6)
        layers=[r for r in rows('layers') if r['size']=='7']
        self.assertEqual(len(layers),575)
        self.assertEqual(sum(int(r['changed_pairs_added']) for r in layers),27232)
        self.assertEqual(sum(int(r['changed_pairs_lost']) for r in layers),15921)
        self.assertEqual(layers[93]['overlap_pairs'],'397')
        self.assertTrue(all(r['flips']=='0' for r in rows('fit_b3') if r['size']=='7'))

    def test_preview_evidence(self):
        for name,w,h,length in [('Compare',504,534,108),('Bentham',252,448,171)]:
            v,=read(name)['streams']
            self.assertEqual((v['width'],v['height'],int(v['nb_frames'])),(w,h,length))
            self.assertEqual(v['r_frame_rate'],'30/1')
        byshot={(row['tag'],row['view']):row for row in rows('timing') if row['group']=='renders'}
        for tag in ['A','B','C','D','L01','L03','L04','Base']:
            for name in ['F015','F094','Portrait','Medium']:
                self.assertEqual(byshot[tag,name]['samples'],'8')
        for shot in ['Face','F015','F094','F210']:
            for field in ('width','height','samples'):
                self.assertEqual(byshot['Hero',shot][field],byshot['Matched',shot][field])
        for group in ['soft/motion','motion']:
            frames={int(r['frame']) for r in rows('motion') if r['source']==group and r['tag']=='D'}
            self.assertEqual(len(frames),100)
            self.assertTrue(set(range(8,29))|set(range(75,111))|{1,575} <= frames)
        self.assertEqual(len(rows('benchmark')),6)

if __name__ == '__main__':
    unittest.main()
