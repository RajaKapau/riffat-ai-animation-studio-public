import unittest,numpy as np,os,json
from direction import *
from observe import separation
class Direction(unittest.TestCase):
    def test_viewer_right(self):
        for yaw in [-90,-31,0,75,172]:
            base=camera_basis(yaw,0)
            for d in [-15,-20,-30,-17.5]:
                u=camera_basis(yaw+d,8)
                self.assertGreater(u[2]@base[0],0)
                self.assertLess(u[2,2],0)
                self.assertAlmostEqual(np.linalg.det(u),1)
                self.assertAlmostEqual(np.degrees(np.arctan2(-u[2]@base[0],u[2]@base[2])),d)
    def test_solver(self):
        a=np.array([0,1,0]);b=unit(np.array([1.,3.,2.]))
        np.testing.assert_allclose(turn(towards(a,b))@a,b,atol=1.e-7)
        self.assertAlmostEqual(float(separation(turn(limit(towards(a,b),5))@a,a)),5)
    def test_calibration(self):
        c=config()
        self.assertEqual([c['nc'][k]['angle'] for k in 'ABC'],[-15,-20,-30])
        self.assertTrue(-30<=c['nc']['D']['angle']<=-15)
        for v in c['nc'].values():self.assertTrue(0<v['elevation']<13)
    def test_projection(self):
        u=camera_basis(-50,6);cam=np.r_[u[2]*2,u.ravel(),2,0,0]
        np.testing.assert_allclose(project(np.array([u[0]*.12]),cam),[[.12,0,2]],atol=1.e-7)
@unittest.skipUnless(os.getenv('WORK_C1'),'private evidence')
class Evidence(unittest.TestCase):
    w=Path(os.environ.get('WORK_C1','.'))
    def test_all(self):
        report=json.loads((self.w/'summary.json').read_text())
        for k in ['A','B','C','D','native']:
            info=report[k]
            self.assertEqual(info['NC']['frames'],239)
            self.assertEqual(info['CU']['frames'],336)
            self.assertEqual(info['NC']['upper_out'],0)
            self.assertEqual(info['NC']['arm_out'],0)
            self.assertEqual(info['CU']['head_out'],0)
            for row in info['NC']['angles_verified']:
                d=config()['nc']['D' if k=='native' else k]['angle']
                np.testing.assert_allclose(row[2:6],d,atol=.001)
    def test_locks(self):
        a=np.load(self.w/'native.npz')
        self.assertEqual(len(set(a['meshhash'])),575)
        self.assertTrue(np.all(a['errors']<3.e-5),a['errors'].max(0))
        self.assertTrue(np.all(np.isfinite(a['poses'])))
    def test_time(self):
        times=json.loads((self.w/'timeline.json').read_text())['mapping']
        self.assertEqual(len(times),575);self.assertTrue((np.diff(times)>0).all())
        for a,b in [(64,78),(191,203),(324,335),(446,457)]:self.assertFalse(any(a<=i<=b for i in times))
if __name__=='__main__':unittest.main()
