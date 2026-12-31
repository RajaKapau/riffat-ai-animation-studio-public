import json
import unittest
from pathlib import Path
import jsonschema
import numpy as np
from fixtures import STYLES, RADII, blueprint
from geometry import construct, validate, fibers

HERE = Path(__file__).resolve().parent


def project(p):
    return np.array(p)/np.linalg.norm(p/RADII), {}


class Foundation(unittest.TestCase):
    def test_schema(self):
        schema = json.loads((HERE/'blueprint.schema.json').read_text())
        for style in STYLES:
            bp = blueprint(style)
            jsonschema.validate(bp,schema)
            validate(bp)
            self.assertEqual(json.loads(json.dumps(bp)),bp)
            self.assertEqual(set(bp['regions']),{x['region'] for x in bp['locks']})

    def test_invalid(self):
        bp = blueprint('short')
        for mode in ('A','B','D'):
            with self.assertRaises(ValueError):
                construct(bp,project,mode=mode)
        bp['locks'][0]['length'] *= 1.5
        with self.assertRaises(ValueError):
            validate(bp)
        bp = blueprint('long')
        bp['replacement_mask'] = ['invalid']
        with self.assertRaises(ValueError):
            validate(bp)

    def test_partial(self):
        bp = blueprint('medium')
        src = construct(bp,project,segments=12,section=6)
        saved = {k:p.vertices.copy() for k,p in src.items()}
        enhanced = construct(bp,project,src,'A')
        partial = construct(bp,project,src,'B')
        for k,p in src.items():
            np.testing.assert_array_equal(saved[k],p.vertices)
            self.assertEqual(4*len(p.triangles),len(enhanced[k].triangles))
            self.assertEqual(p is partial[k],p.region not in bp['replacement_mask'])

    def test_orientation(self):
        for name in STYLES:
            bp = blueprint(name)
            for k,p in construct(bp,project).items():
                if k=='cap':
                    continue
                n = bp['controls']['section']
                v = p.vertices
                tri = p.triangles[:-2*(n-2)]
                a,b,c = v[tri].transpose(1,0,2)
                radial = v-np.repeat(v.reshape(-1,n,3).mean(1),n,axis=0)
                self.assertTrue(((np.cross(b-a,c-a)*radial[tri].mean(1)).sum(1)>0).all())
                self.assertGreater(np.linalg.det(v[p.triangles]).sum(),0)
                self.assertGreater(np.linalg.norm(v/RADII,axis=1).min(),1.)
                self.assertTrue(np.isfinite(p.uv).all())

    def test_density(self):
        bp = blueprint('short')
        parts = construct(bp,project)
        self.assertEqual(len(fibers(bp,parts,0,project)),0)
        a = fibers(bp,parts,4,project)
        b = fibers(bp,parts,4,project)
        np.testing.assert_array_equal(np.vstack(a),np.vstack(b))
        self.assertGreater(len(fibers(bp,parts,7,project)),len(a))
        bp['scalp']['mask'] = [0]*4
        self.assertFalse(fibers(bp,parts,4,project))

    def test_results(self):
        data = json.loads((HERE.parents[1]/'validation/hair01.json').read_text())
        for style in STYLES:
            case = data['native'][style]
            self.assertTrue(case['reload_equal'] and case['audit']['head_unchanged'])
            self.assertEqual(case['audit']['inside_fiber_cvs'],0)
            for mode in 'ABC':
                row = case[mode]
                self.assertGreater(row['mean_iou'],.95)
                self.assertLess(row['max_root_error_mm'],.01)
                for key in ['invalid_uv','degenerate_faces','scalp_triangle_pairs','cap_gap_rays',
                            'unexpected_overlap_pairs','winding_errors']:
                    self.assertEqual(row[key],0)
        self.assertTrue(data['bound']['repeat_equal'])
        self.assertEqual(data['fitted']['inside_cvs'],0)
        self.assertGreater(data['ex']['smoke']['max_root_mm'],1)
