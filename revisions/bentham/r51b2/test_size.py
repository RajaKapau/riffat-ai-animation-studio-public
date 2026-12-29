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
        points=np.array([[.04,-.15,1.36],[-.04,-.15,1.36],[.04,-.15,1.18],[.04,-.15,1.36]])
        for a in size['anchors'].values():
            d=offset(points,np.array([1,1,1,0],bool),self.p['refinement'],a,size['guards'])
            self.assertTrue((d[:2,1]<0).all())
            np.testing.assert_allclose(d[0],d[1]*[-1,1,1])
            self.assertFalse(d[2:].any())
            self.assertGreater(d[0,2],0)
            self.assertGreater(d[0,0],0)

    def test_amount_not_projection(self):
        shape=self.p['refinement']
        size=self.p['size']
        mask=np.ones(4,bool)
        points=np.array([[.07,-.16,1.37],[-.07,-.16,1.37],[.07,-.16,1.31],[-.07,-.16,1.31]])
        prev=np.zeros(3)
        for tag in ('6','7'):
            d=offset(points,mask,shape,size['anchors'][tag],size['guards'])
            ratios=np.array([np.ptp(d[:,0])/.14,np.ptp(d[:,2])/.06,-d[0,1]/.06])
            self.assertTrue(np.all(ratios>prev))
            self.assertLess(np.ptp(ratios),.02)
            self.assertLess(d[2,2],0)
            prev=ratios

    def test_rotated_character(self):
        shape=self.p['refinement']
        size=self.p['size']
        mask=np.ones(2,bool)
        points=np.array([[-.069,-.137,1.37],[.092,-.13,1.29]])
        def shift(v,s):return offset(v,mask,s,size['anchors']['7'],size['guards'])
        cfg=dict(shape,up=[1,0,0],forward=[0,0,-1],origin=[2,3,4])
        rotated=shift(points[:,[2,0,1]]+cfg['origin'],cfg)
        np.testing.assert_allclose(rotated,shift(points,shape)[:,[2,0,1]],atol=1e-11)

    def test_waist_and_bridge(self):
        # Preserve the waist trim throughout the small fold at frames 67–72.
        verts=np.array([[.049,-.12,1.24],[.003,-.119,1.324],[.003,-.14,1.335]])
        for anchor in self.p['size']['anchors'].values():
            d=offset(verts,np.ones(3,bool),self.p['refinement'],anchor,self.p['size']['guards'])
            self.assertFalse(d[0].any())
            np.testing.assert_allclose(d[1],d[2],atol=1e-10)

    def test_measured_box(self):
        from measure import dimensions,envelope
        points=np.array([[-1,2,-1],[1,2,-1],[1,2,1],[-1,2,1]],float)
        m=dict(grid_box=[2,-1,1],min_depth=1,split=0)
        dims=dimensions(points,np.ones(4,bool),m)
        self.assertEqual([dims[n] for n in ['width','height','projection']],[2,2,1])
        vol,_=envelope(points,np.array([[0,1,2],[0,2,3]]),m,.125)
        self.assertEqual(vol,dict(upper=2,lower=2,total=4))

if __name__=='__main__':unittest.main()
