import unittest,json
from pathlib import Path
from slide import compose
import numpy as np
class Mask(unittest.TestCase):
    def test_exclusion(self):
        p=json.loads(Path(__file__).with_name('profile.json').read_text())
        frames=[np.full((16,10),i+1) for i in range(p['count'])]
        masked={i for a,b,_ in p['mask'] for i in range(a,b+1)}
        for i in range(1,len(frames)+1):
            values=set(np.unique(compose(frames,i,p['mask'])))
            self.assertFalse(values & masked)
            if i not in masked:self.assertEqual(values,{i})
    def test_direction(self):
        frames=np.arange(3)[:,None,None]*np.ones((3,6,6))
        self.assertEqual(compose(frames,2,[(2,2,'up')])[-1,0],2)
        self.assertEqual(compose(frames,2,[(2,2,'right')])[0,0],2)
