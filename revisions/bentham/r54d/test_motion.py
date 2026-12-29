import unittest
from motif import *
class Stage(unittest.TestCase):
    def test_motion(self):
        expected=[v[:3] for v in layout(1)]
        for f in range(1,576):
            layers=layout(f)
            self.assertEqual([v[:3]for v in layers],expected)
            self.assertTrue(all(a[3]>b[3] for a,b in zip(layers,layers[1:])))
            for _,shape,k,z,x,y,r,a,b in layers:
                self.assertGreater(r,0)
                if z<1:
                    self.assertLess(abs(x)+r,ASPECT/2)
                    self.assertGreater(y-r,.46)
    def test_beat(self):
        for f in beats()['transition_peaks']:
            def width(i):return next(t[6]for t in layout(i) if t[0]=='Wave00')
            self.assertGreater(width(f),max(width(f-1),width(f+1)))
    def test_ornaments(self):
        self.assertGreater(len(model('heart',1)),100)
        self.assertGreater(len(layout(7,'C')),len(layout(7,'B')))
        self.assertEqual(len(layout(1,'A')),1)
if __name__=='__main__':unittest.main()
