import unittest
from types import SimpleNamespace
import numpy as np
from fit import estimate,residual,linear
from shader import validate,family,SCHEMA,audit,HERE
from recover import read
from regions import inside,sample


class ColorTests(unittest.TestCase):
    def test_closure(self):
        registry=read(HERE.parents[1]/'knowledge/registries/artist.json')
        hair=registry['hair_production']
        self.assertEqual(hair['dynamics_default'],'A Legacy')
        self.assertTrue({'C',*(f'C{i}' for i in range(1,7))}.issubset(hair['experimental']))
        self.assertEqual(registry['experimental_hair072']['new_controls'],[])
        self.assertFalse(registry['shader_review']['enabled_by_default'])
        self.assertEqual(SCHEMA['defaults'],dict(mode='A',slots={}))

    def test_families(self):
        for r,f in [('face','anime_npr'),('hair','hybrid'),('leather','realistic_pbr')]:
            self.assertEqual(family(r),f)
        p=dict(version=SCHEMA['version'],slots={'2':dict(role='silk',gain=[1,1,1])})
        for k in 'ABC':
            validate(p,k)
        for bad in [float('nan'),0,2]:
            p['slots']['2']['gain'][0]=bad
            with self.assertRaises(ValueError):
                validate(p,'B')

    def test_roles(self):
        image=SimpleNamespace(name='x',colorspace_settings=SimpleNamespace(name='sRGB'))
        node=SimpleNamespace(type='TEX_IMAGE',label='BaseMap',image=image)
        m=SimpleNamespace(node_tree=SimpleNamespace(nodes=[node]))
        self.assertEqual(audit(m),[['BaseMap','x','sRGB']])
        for label in ['NormalMap','Skin Mask','MRA Map','SDF Shadow Map','unknown']:
            node.label=label
            with self.assertRaises(ValueError):
                audit(m)

    def test_registration(self):
        a=np.arange(20*20,dtype='uint8').reshape(20,20)
        shot=[0,[10,10,20],20,20,4]
        np.testing.assert_array_equal(sample(a,shot,True),a)
        self.assertEqual(inside(a<30,True,2).sum(),0)

    def test_srgb(self):
        np.testing.assert_allclose(linear(np.array([0,128,255])),[0,.215861,1],atol=.000002)

    def test_bounds(self):
        r=np.ones((3,3))*9
        np.testing.assert_array_equal(estimate([r]),np.ones_like(r))
        np.testing.assert_array_equal(estimate([r,-r]),np.ones_like(r))
        self.assertLess(estimate([r,r]).max(),1.4)
        self.assertGreater(estimate([-r,-r]).min(),.70)

    def test_bad_pixels(self):
        a=np.full((150,3),120,dtype='uint8')
        self.assertIsNone(residual(a,a*0))
        self.assertIsNone(residual(a,np.full_like(a,251)))
        self.assertIsNone(residual(a[:20],a[:20]))
        np.testing.assert_array_equal(residual(a,a),np.zeros((3,3)))
