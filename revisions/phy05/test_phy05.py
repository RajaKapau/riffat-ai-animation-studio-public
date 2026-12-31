import unittest
from base import (ROOT, np, json, p3, f, REFERENCE, REGISTRY, evaluate, resolve,
                  certify, area, internal)
from pipeline import check_profile
from transfer import binding, region, costume


class Artist(unittest.TestCase):
    def setUp(self):
        self.m=p3.prev.Fixture()
        self.g=np.zeros((80,*self.m.bind.shape))
        self.g[2:18,f.center(self.m),0]=.001*np.sin(np.linspace(0,np.pi,16))**4

    def test_registry(self):
        self.assertEqual(set(REGISTRY['controls']),{'GMI','IMI','IMA'})
        self.assertFalse(REGISTRY['enabled_by_default'])
        for level in range(1,21):
            profile=dict.fromkeys(REFERENCE,level)
            if level>10:
                with self.assertRaises(ValueError):
                    resolve(self.m,profile)
            row=resolve(self.m,profile,extreme=True)
            targets=row['model_targets']
            self.assertEqual(targets['GMI'],level/8)
            self.assertEqual(targets['IMI'],level/4)
            self.assertAlmostEqual(targets['IMA'],19*(19/12)**((level-5)/4))
            self.assertEqual(row['saturated'],level>=14)

    def test_invalid(self):
        for level in (0,True,-1,1.1,21,'1'):
            with self.assertRaises(ValueError):
                resolve(self.m,dict(REFERENCE,IMA=level))
        for who,volume in [('unknown',400),('verified_adult',450)]:
            with self.assertRaises(ValueError):
                check_profile(dict(subject=who,volume_ml=volume))

    def test_off(self):
        for key in REFERENCE:
            a,u,_=evaluate(self.m,self.g,60,dict(REFERENCE,**{key:'OFF'}))
            np.testing.assert_array_equal(u,0)
            np.testing.assert_array_equal(a,0 if key=='GMI' else self.g)
        for gain in (1,5,10):
            a,u,_=evaluate(self.m,self.g*0,60,dict(REFERENCE,GMI=gain))
            np.testing.assert_array_equal(a+u,0)

    def test_reference(self):
        a,u,_=evaluate(self.m,self.g,60,REFERENCE)
        np.testing.assert_array_equal(a,self.g)
        np.testing.assert_array_equal(u,internal.dual(self.m,self.g,60)[0])

    def test_independence(self):
        for k in ('IMI','IMA'):
            outputs=[]
            for l in (1,5,10):
                a,u,_=evaluate(self.m,self.g,60,dict(REFERENCE,**{k:l}))
                np.testing.assert_array_equal(a,self.g)
                outputs.append((internal.peak(u[:,f.center(self.m)]),area(self.m,u)))
            self.assertTrue(np.all(np.diff(np.array(outputs)[:,int(k=='IMA')])>0))
            if k=='IMA':
                self.assertLess(np.ptp(np.array(outputs)[:,0]),.00001)

    def test_reordered_topology(self):
        m=self.m
        ids=m.ids[0][::-1]
        tri=len(ids)-1-m.shells[0]
        pin=m.gate[ids]==0
        w,scale,origin,c=binding(m,0,m.bind[ids],tri,pin)
        self.assertEqual(ids[c],f.center(m))
        np.testing.assert_allclose(w[~pin].sum(1),1)
        np.testing.assert_array_equal(w[pin],0)
        with self.assertRaises(ValueError):
            binding(m,0,m.bind[ids],tri[:-1],pin)
        _,result=region(m,0,m.bind[ids],tri,pin,self.g)
        self.assertEqual(result['inversions'],0)

    def test_costume_registration(self):
        with self.assertRaises(ValueError):
            costume(self.m.bind,self.g,self.m.bind[:4]+1,np.array([[0,1,2]]))

    def test_safety(self):
        bad=self.g.copy()
        bad[:,f.center(self.m),0]=.05
        self.assertFalse(certify(self.m,self.g,bad)['combined']['safe'])

    def test_measurements(self):
        data=json.loads((ROOT/'validation/phy05.json').read_text())
        self.assertEqual(len(data['sweep']),46)
        for r in data['sweep']:
            if r['status']=='PASS':
                for field in r['quality'].values():
                    self.assertTrue(field['safe'])
                    self.assertLessEqual(field['max_strain_pct'],41)
                    self.assertEqual(field['inversions'],0)
                    self.assertEqual(field['pin_mm'],0)
            if min(r['requested'].values())==20:
                self.assertGreater(r['quality']['combined']['inversions'],0)
                self.assertNotEqual(r['status'],'PASS')
        self.assertEqual(data['blender']['reload']['intersections'],0)
        self.assertLess(data['blender']['reload']['reload_mm'],.001)
