import unittest,numpy as np
from stage import cards,windows
from solve import pose,apply,camera,px
class Projection(unittest.TestCase):
    def test_occlusion(self):
        for lo,hi,_ in windows:
            for f in range(lo,hi+1):
                l,t,r,b=list(cards(f))[1][1]
                self.assertTrue(l<=0 and t<=0 and r>=1 and b>=1)
    def test_point(self):
        for yaw in [-55,16,64]:
            c=camera([yaw,12,14,.87],np.zeros(3),[.34,.4],58)
            np.testing.assert_allclose(px(np.zeros((1,3)),c),[[.34*180,128]])
    def test_reach(self):
        a=np.array([[0.,0,0]]);b=np.array([[0.,1,0]]);c=np.array([[0.,1,1]])
        d=np.array([[1.,.1,.3]])
        u,e=pose(a,b,c,d,b)
        np.testing.assert_allclose(a+apply(u,b-a+apply(e,c-b)),d)
