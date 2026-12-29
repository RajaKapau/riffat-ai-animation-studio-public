import json
import unittest
from pathlib import Path
import jsonschema
import numpy as np
from sizing import levels,weights,offset,set_controls

folder=Path(__file__).parent
class Scene(dict):
    def update_tag(self): pass

class SizeTests(unittest.TestCase):
    def setUp(self):
        self.p=json.loads((folder/'bentham.json').read_text())
        self.schema=json.loads((folder/'size.schema.json').read_text())

    def test_profile(self):
        jsonschema.Draft202012Validator.check_schema(self.schema)
        jsonschema.validate(self.p,self.schema)
        self.assertEqual(levels(self.p),[5,6,7])
        self.assertEqual(self.p['controls'],dict(bust_size=5,bust_shape=1,bounce=4))
        self.assertEqual(self.p['size']['baseline'],self.p['controls']['bust_size'])
        for invalid in (0,11,6.4):
            self.p['controls']['bust_size']=invalid
            with self.assertRaises(jsonschema.ValidationError):
                jsonschema.validate(self.p,self.schema)

    def test_anchors(self):
        for i,row in enumerate(np.eye(3)):
            np.testing.assert_equal(list(weights(self.p,i+5).values()),row)
        for value in (1,4,5.25,8,10,11,float('nan')):
            with self.assertRaises(ValueError):weights(self.p,value)

    def test_future_interpolation(self):
        self.p['size']['interpolation']=True
        self.assertEqual(weights(self.p,5.75),{5:.25,6:.75,7:0})
        self.assertEqual(weights(self.p,6.25),{5:0,6:.75,7:.25})
        with self.assertRaises(ValueError):weights(self.p,7.1)

    def test_isolation(self):
        scene=Scene(bust_size=5,bust_shape=1.,Bounce=4)
        set_controls(scene,self.p,bust_size=7)
        self.assertEqual(scene,dict(bust_size=7,bust_shape=1.,Bounce=4))
        with self.assertRaises(ValueError):set_controls(scene,self.p,bust_size=6,bounce=2.5)
        self.assertEqual(scene['bust_size'],7)

    def test_masks(self):
        size=self.p['size']
        points=np.array([[.04,-.15,1.36],[-.04,-.15,1.36],[.04,-.15,1.25],[.04,-.15,1.36]])
        for a in size['anchors'].values():
            d=offset(points,np.array([1,1,1,0],bool),self.p['refinement'],a,size['guards'])
            self.assertTrue((d[:2,1]<0).all())
            np.testing.assert_allclose(d[0],d[1]*[-1,1,1])
            self.assertFalse(d[2:].any() or d[:,2].any())

if __name__=='__main__':unittest.main()
