import numpy as np,unittest
from reflect import mirror,camera_basis
class Side(unittest.TestCase):
    def test_reflection(self):
        for front in [-155,-33,10,68,179]:
            for angle in [15,20,30]:
                center=np.array([.8,.2,1.1])
                side,up,facing=camera_basis(front,0)
                cam=center+2.6*camera_basis(front-angle,10)[2]
                result=mirror(cam,center,side)
                self.assertGreater((cam-center)@side,0)
                self.assertLess((result-center)@side,0)
                self.assertAlmostEqual(result[2],cam[2])
                self.assertAlmostEqual(np.linalg.norm(result-center),2.6)
                np.testing.assert_allclose(mirror(result,center,side),cam,atol=1e-7)
                np.testing.assert_allclose(result-center,2.6*camera_basis(front+angle,10)[2],atol=1e-7)
if __name__=='__main__':unittest.main()
