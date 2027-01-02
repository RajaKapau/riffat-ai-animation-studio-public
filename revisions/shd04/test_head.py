import unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
from head import validate,ROLES,PRESETS,preflight
from diagnose import edge,read


def fixture():
    return dict(slots={k:i for i,k in enumerate(ROLES)},sdf_verified=True,
                iris_tint=[.3]*4,hair_sheen=[.8]*4,
                atlas={k:[.5,.5,.1,.12] for k in ('nose','lips','cheek','lid','sclera','iris','pupil')})


class HeadTests(unittest.TestCase):
    def test_candidates(self):
        self.assertEqual(validate(fixture(),'A'),{})
        self.assertNotEqual(validate(fixture(),'B'),validate(fixture(),'C'))
        self.assertTrue(PRESETS['review_only'])
        with self.assertRaises(ValueError):
            validate(fixture(),'D')

    def test_sdf_unconfirmed(self):
        p=fixture()
        p['sdf_verified']=False
        with self.assertRaises(ValueError):
            validate(p,'B')

    def test_invalid_data(self):
        for x in [0,-.01,2,float('nan')]:
            p=fixture()
            p['atlas']['lid'][2]=x
            with self.assertRaises(ValueError):
                validate(p,'C')
        p=fixture()
        p['hair_sheen'][2]=float('inf')
        with self.assertRaises(ValueError):
            validate(p,'B')

    def test_slot_alias(self):
        p=fixture()
        p['slots']['iris']=p['slots']['face']
        with self.assertRaises(ValueError):
            validate(p,'C')
        with self.assertRaises(ValueError):
            preflight(SimpleNamespace(material_slots=[]),fixture())

    def test_highlight_budget(self):
        for k in 'BC':
            c=PRESETS[k]
            self.assertLessEqual(1.105*c['catch'],1)
            self.assertLess(1.43*c['sheen'],1)
            self.assertTrue(0<c['window']<1)
            self.assertTrue(0<c['physical']<1)
            self.assertLess(c['parallax'],.05)

    def test_gradient(self):
        a=np.zeros((8,12,3),'uint8')
        box=(0,0,12,8)
        self.assertEqual(edge(a,box)['p95'],0)
        a[:,5:]=245
        self.assertEqual(edge(a,box)['p95'],245)
        ramp=np.broadcast_to(np.arange(12,dtype='uint8')[None,:,None],a.shape)
        self.assertLess(edge(ramp,box)['p95'],2)

    def test_recovery(self):
        here=Path(__file__).parent
        rec=read(here/'recovery-manifest.json')
        self.assertFalse(rec['enabled_by_default'])
        self.assertEqual(len(rec['exports']),len(set(rec['exports'])))
        self.assertEqual(rec['parent'],'ac3d982a925006b4d93d3d181322eaa64ed30368')
        self.assertEqual(len(rec['fallback']),2)
