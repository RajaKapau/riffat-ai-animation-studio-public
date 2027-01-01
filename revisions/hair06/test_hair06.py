"""Synthetic checks without the private profile or Blender."""
import unittest
import json
import numpy as np
from builder import HERE,REG,FIELDS,controls,check,channels
from calibrate import suggest


class MaterialTests(unittest.TestCase):
    def test_switches(self):
        self.assertEqual(REG['default'],'A')
        low,high=controls('B'),controls('C')
        self.assertEqual({k for k in low if low[k]!=high[k]}, {'Fiber','Window','Ink'})
        self.assertEqual(controls('C',dict.fromkeys(REG['C'],0)),low)
        for bad in (-1,1.01,np.nan):
            with self.assertRaises(ValueError):
                controls('C',{'Window':bad})

    def test_channels(self):
        class Stub:
            def node(self,*args,**kw):
                return kw['Color']
        profile=json.loads((HERE/'fixture.json').read_text())
        mask={0:[1,2,3],'Alpha':4}
        for k,expected in [('0',[1,2,3,4]),('1',[4,1,4,4])]:
            self.assertEqual(channels(Stub(),mask,profile['slots'][k]['layout']),expected)

    def test_attributes(self):
        a={k:np.array([0.,1.]) for k in FIELDS}
        a['strand_direction']=np.array([[0.,0,1],[0.,1,0]])
        ids=np.arange(2)
        check(a,ids,2)
        for k in a:
            broken={**a,k:a[k]*3}
            with self.assertRaises(ValueError):
                check(broken,ids,2)

    def test_color(self):
        base=dict(n=800,rgb=[163,128,91])
        light=dict(n=800,rgb=[192,155,115])
        self.assertEqual(suggest([(light,base)])['gain'],[1]*3)
        self.assertEqual(suggest([(base,base)]*2)['gain'],[1]*3)
        fitted=suggest([(light,base)]*2+[(base,light)])
        self.assertTrue(all(1<v<=1.45 for v in fitted['gain']))
        clipped=dict(n=800,rgb=[255,235,192])
        self.assertEqual(suggest([(clipped,base)]*3)['views'],0)
