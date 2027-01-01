import json
import unittest
from pathlib import Path

import numpy as np
import jsonschema
from sculpt import construct, followers, groom, selected, distribution
from measure import clear_path, project, score, compare, capsule, mesh_checks
from fixtures import blueprint


def recipe():
    bp = blueprint('short')
    bp['scalp']['primary_direction'] = [0,.35,.8]
    bp['locks'] = bp['locks'][:2]
    belt = dict(id='loop', center=[0,.49,.8], axis=[0,1,.6],
                up=[0,0,1], radii=[.27,.31], turns=3,
                width=.052, depth=.04, span=.061, lift=.026, parent='cap')
    fit = {q['id']:dict(parent='loop0' if not i else bp['locks'][0]['id'],
                        group='tail', axis=[1,0,0],
                        diameters=[[0,.2,.1],[.55,1,.7],[1,1,1]])
           for i,q in enumerate(bp['locks'])}
    return dict(blueprint=bp,fit=fit,braids=[belt],radii=[.8,.84,1])


class FittedStyle(unittest.TestCase):
    def test_contract(self):
        doc = recipe()
        bp = doc['blueprint']
        schema = Path(__file__).parents[1]/'hair01'/'blueprint.schema.json'
        jsonschema.validate(bp,json.loads(schema.read_text()))
        self.assertEqual(len(construct(doc)),6)

    def test_loop_seam(self):
        parts = construct(recipe())
        for k in range(3):
            p = parts['loop'+str(k)]
            edges = np.vstack([p.triangles[:,[0,1]], p.triangles[:,[1,2]], p.triangles[:,[2,0]]])
            _, counts = np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
            self.assertTrue((counts==2).all())
            self.assertTrue(p.anchor['closed'])
            self.assertFalse(np.allclose(p.guide[0],p.guide[-1]))

    def test_cap_flow(self):
        p = construct(recipe())['cap']
        self.assertGreater(p.vertices[0,1],.2)
        v = p.vertices[p.triangles]
        self.assertTrue((np.sum(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0])*v[:,0],1)>0).all())

    def test_winding_uv(self):
        for part in construct(recipe()).values():
            q = mesh_checks(part.vertices,part.triangles,part.uv)
            self.assertTrue(q['finite'])
            for key in ('degenerate','uv_outside','uv_flat','repeated_directed_edges'):
                self.assertEqual(q[key],0)

    def test_tip(self):
        p = construct(recipe())['L0-00']
        ring = p.vertices.reshape(len(p.guide),-1,3)
        diameter = np.linalg.norm(ring[:,0]-ring[:,6],axis=1)
        self.assertLess(diameter[-1],.03*max(diameter))
        self.assertLess(diameter[0],diameter[15])

    def test_invalid(self):
        doc = recipe()
        doc['fit']['L0-00']['parent'] = 'L0-01'
        with self.assertRaises(ValueError):
            construct(doc)
        doc = recipe()
        doc['fit']['L0-00']['diameters'][1][0] = 0
        with self.assertRaises(ValueError):
            construct(doc)
        doc = recipe()
        doc['braids'][0]['turns'] = 2.3
        with self.assertRaises(ValueError):
            construct(doc)

    def test_external_gate(self):
        data = dict(offsets=[0,3,6,9],guides=[1,0,0],
                    points=np.array([[0.,0,z] for z in [0,1,2,0,8,9,0,1,2]]))
        self.assertEqual(len(list(groom(data,np.linalg.norm,.01,2))),1)

    def test_masked_view(self):
        camera = [0,0,8,8,2,30]
        np.testing.assert_allclose(project([[2,0,1]],camera,[8,8]),[[12,6,0]])
        with self.assertRaises(ValueError):
            project([[0,-16,0]],camera,[8,8])
        a = np.array([1,1,0])
        b = np.array([0,1,1])
        views = dict(front=dict(camera=camera,mask=a,visible=b),back=dict(inferred=True))
        answer = compare(views,dict(mesh=lambda cam:b))
        self.assertEqual(list(answer),['front'])
        self.assertEqual(answer['front']['mesh']['iou'],.5)
        self.assertIsNone(score(a,b,b*0)['iou'])

    def test_followers(self):
        p = construct(recipe())['L0-01']
        lines = list(followers(p,3,12,43))
        self.assertEqual(len(lines),3)
        np.testing.assert_array_equal(lines,list(followers(p,3,12,43)))

    def test_inside_segment(self):
        a = np.array([-1.,0,0])
        b = -a
        self.assertEqual(capsule(a,b,.01,np.linalg.norm),'contact')
        self.assertEqual(capsule(a,b,.01,lambda v:np.linalg.norm(v-[.37,0,0])),'contact')
        self.assertEqual(capsule(a,b,.1,lambda v:np.linalg.norm(v-[.37,.2,0])),'clear')
        self.assertEqual(capsule(a,b,.2,lambda v:np.linalg.norm(v-[.37,.2,0]),0),'uncertain')

    def test_modes_and_mask(self):
        d = recipe()
        d['partial'] = ['L0-01']
        self.assertFalse(selected(d,'A'))
        self.assertEqual(list(selected(d,'B')),d['partial'])
        self.assertEqual(len(selected(d,'C')),6)
        bp = d['blueprint']
        bp['scalp']['mask'] = [0]*4
        self.assertFalse(list(distribution(bp,selected(d,'B')['L0-01'],12)))
        d['partial'] = ['absent']
        with self.assertRaises(ValueError):
            selected(d,'B')

    def test_folded_cap(self):
        doc = recipe()
        doc['blueprint']['scalp']['primary_direction'] = [0,0,-1]
        with self.assertRaisesRegex(ValueError,'folds'):
            construct(doc)

    def test_strand_gate(self):
        p = np.array([[-1,.11,0],[1,.11,0]])
        # At six levels the half interval (1/64) exceeds the actual gap (.01).
        self.assertFalse(clear_path(p,.1,np.linalg.norm))
        self.assertTrue(clear_path(p,.1,np.linalg.norm,steps=8))
        self.assertFalse(clear_path(p,.1,np.linalg.norm,margin=.012,steps=8))
