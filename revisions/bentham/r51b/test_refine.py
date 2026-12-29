import json
import unittest
from pathlib import Path
import numpy as np
from refine import displacement

class RefinementTests(unittest.TestCase):
    def setUp(self):
        self.cfg = json.loads(Path(__file__).with_name("bentham-v1.json").read_text())["refinement"]
        self.points = np.array([[.05,-.15,h] for h in (1.29,1.327,1.383,1.458,1.5)])
        self.mask = np.ones(len(self.points),bool)

    def test_lock_and_mask(self):
        d = displacement(self.points, self.mask, self.cfg)
        self.assertEqual(np.flatnonzero(d.any(axis=1)).tolist(),[2])
        self.assertAlmostEqual(d[2,1],-.01)
        self.assertFalse(d[:,2].any())
        self.mask[2] = False
        self.assertFalse(displacement(self.points,self.mask,self.cfg).any())

    def test_symmetry(self):
        mirror = [-1,1,1]
        actual = displacement(self.points*mirror,self.mask,self.cfg)
        np.testing.assert_allclose(actual,displacement(self.points,self.mask,self.cfg)*mirror)

    def test_other_basis(self):
        cfg = dict(self.cfg, up=[1,0,0], forward=[0,0,-1], origin=[2,3,4])
        expected = displacement(self.points,self.mask,self.cfg)
        actual = displacement(self.points[:,[2,0,1]]+cfg["origin"],self.mask,cfg)
        np.testing.assert_allclose(actual,expected[:,[2,0,1]],atol=1e-12)

    def test_invalid_config(self):
        for cfg in [dict(self.cfg,up=self.cfg["forward"]),dict(self.cfg,height=[1.2,1.4,1.5])]:
            with self.assertRaises(ValueError):
                displacement(self.points,self.mask,cfg)

if __name__ == "__main__":
    unittest.main()
