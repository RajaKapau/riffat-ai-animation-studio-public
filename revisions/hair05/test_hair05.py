import unittest
import numpy as np
from engine import build,filaments,fingerprint,silk,world
from test_hair02 import recipe
from measure import mesh_checks


def fixture():
    d=recipe()
    d['blueprint']['controls']['section']=12
    d['partial']=[next(iter(d['fit']))]
    d['fit'][d['partial'][0]]['wisps']=3
    return d


class Reconstruction(unittest.TestCase):
    def test_three_modes(self):
        d=fixture()
        self.assertFalse(build(d,'enhancement'))
        self.assertEqual(list(build(d,'partial')),d['partial'])
        self.assertEqual(len(build(d,'full')),6)
        with self.assertRaises(ValueError):
            build(d,'other')

    def test_fail_closed(self):
        for change in [[],['unknown']]:
            d=fixture()
            d['partial']=change
            with self.assertRaises(ValueError):
                build(d,'partial')
        d=fixture()
        d['blueprint']['controls']['section']=9
        with self.assertRaises(ValueError):
            build(d,'full')

    def test_integrity(self):
        d=fixture()
        parts=build(d,'full')
        self.assertEqual(fingerprint(parts),fingerprint(build(d,'full')))
        for p in parts.values():
            q=mesh_checks(p.vertices,p.triangles,p.uv)
            self.assertTrue(q['finite'])
            for key in ('degenerate','uv_flat','repeated_directed_edges'):
                self.assertEqual(q[key],0)

    def test_native(self):
        d=fixture()
        p=build(d,'partial')
        lines=list(filaments(d,p))
        self.assertEqual(len(lines),3)
        for _,line,kind in lines:
            self.assertEqual(kind,'native')
            v,f,uv=silk(line,.0002,.08)
            self.assertTrue(np.isfinite(world(d,v)).all())
            self.assertEqual(mesh_checks(v,f,uv)['degenerate'],0)

    def test_interchange(self):
        d=fixture()
        d['groom_bounds']=[[[-1,-1,-1],[1,1,1]]]
        line=np.linspace([0,0,0],[0,0,.1],8)
        groom=dict(points=world(d,line),offsets=[0,8],guides=[1])
        rows=list(filaments(d,{},groom))
        self.assertEqual(rows[0][2],'guide')
        np.testing.assert_allclose(rows[0][1],line,atol=1e-10)
        groom['points'][0]=np.nan
        self.assertFalse(list(filaments(d,{},groom)))


if __name__=='__main__':
    unittest.main()
