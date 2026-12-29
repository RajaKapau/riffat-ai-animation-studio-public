import unittest
from surface_integrity import policy, angle


class Integrity(unittest.TestCase):
    def test_angles(self):
        self.assertAlmostEqual(angle([1,0,0], [.5,.866,0]), 60)
        self.assertEqual(angle([1,0,0], [1.00000001,0,0]), 0)

    def test_scope(self):
        rules = policy({'1': {'faces':[4]}, '2': {}})
        self.assertEqual(rules[1]['faces'], {4})
        self.assertFalse(rules[2]['faces'])
        for bad in ({'jump_deg':-2}, {'bend_deg':float('nan')}, {'weight_jump':2}, {'face':[3]}):
            with self.assertRaises(ValueError):
                policy({'0':bad})


class EdgeProtection(unittest.TestCase):
    """A flat tetrahedron surrogate with one selected face and explicit corner normals."""
    def setUp(self):
        from types import SimpleNamespace as V
        self.rules = {'0': {'faces':[0]}}
        self.mesh = V(has_custom_normals=False, uv_layers=V(active=None), polygons=[],
                      vertices=[V(groups=[]) for _ in range(4)], loops=[], edges=[], corner_normals=[])
        lookup = {}
        for index, tri in enumerate([(0,1,2), (0,3,1), (0,2,3), (1,3,2)]):
            n = (0., 0., 1.) if not index else (.1, 0., .994987437)
            self.mesh.polygons.append(V(index=index, loop_indices=range(index*3, index*3+3),
                                         normal=n, use_smooth=bool(index), area=1, material_index=0))
            for a,b in zip(tri,tri[1:]+tri[:1]):
                key = tuple(sorted((a,b)))
                if key not in lookup:
                    lookup[key] = len(lookup)
                    self.mesh.edges.append(V(use_seam=False, use_edge_sharp=False, vertices=key))
                self.mesh.loops.append(V(vertex_index=a,edge_index=lookup[key]))
                self.mesh.corner_normals.append(V(vector=n))

    def audit(self):
        from surface_integrity import inspect_mesh
        return inspect_mesh(self.mesh,self.rules)

    def test_flat_scope(self):
        self.assertEqual(self.audit()['eligible'], [0])
        self.mesh.polygons[0].use_smooth = True
        self.assertFalse(self.audit()['eligible'])

    def test_custom_or_seam(self):
        self.mesh.has_custom_normals = True
        self.assertIn('custom_normals',self.audit()['blocked'][0])
        self.mesh.has_custom_normals = False
        self.mesh.edges[0].use_seam = True
        self.assertIn('authored_edge',self.audit()['blocked'][0])

    def test_stale_material(self):
        self.mesh.polygons[0].material_index = 1
        with self.assertRaises(ValueError):
            self.audit()

    def test_weight_and_bend(self):
        from types import SimpleNamespace
        self.mesh.vertices[0].groups.append(SimpleNamespace(weight=.5,group=1))
        self.mesh.polygons[2].normal = (1.,0.,0.)
        self.assertEqual(self.audit()['blocked'][0], ['crease','weight_jump'])
