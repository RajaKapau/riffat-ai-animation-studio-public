"""Exercise a mapped source independently of the normalized lock builder."""
import json
from pathlib import Path
import tempfile
import unittest
import numpy as np
from enhance import run


class Source(unittest.TestCase):
    def test_pins_and_backoff(self):
        t=np.linspace(0,1,31)
        x=np.array([[u,0,-v*.2] for v in t for u in (-.01,.01)])
        f=np.array([q for i in range(0,60,2) for q in [(i,i+1,i+2),(i+2,i+1,i+3)]])
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            np.savez(root/'mesh.npz',x=x,faces=f,slots=np.ones(len(f),int),
                     edges=np.vstack([f[:,[0,1]],f[:,[0,2]],f[:,[1,2]]]))
            np.savez(root/'positions.npz',B=x,labels=np.zeros(len(x),int))
            (root/'mapping.json').write_text(json.dumps(dict(slots=[1],
                groups=[dict(vertices=list(range(len(x))),id='ribbon',region='front')])))
            for size in (4,5000):
                (root/'blueprint.json').write_text(json.dumps(dict(
                    enhance=dict(ribbon=dict(anchor=.2,tip_mm=[size,0,0])))))
                run(root)
                y=np.load(root/'enhanced.npz')['x']
                np.testing.assert_array_equal(y[:12],x[:12])
                if size==4:
                    self.assertAlmostEqual(float(np.linalg.norm(y[-1]-x[-1])),.004)
                else:
                    np.testing.assert_array_equal(y,x)


if __name__=='__main__':
    unittest.main()
