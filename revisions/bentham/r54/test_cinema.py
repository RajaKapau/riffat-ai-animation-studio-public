"""Synthetic lens, cue, cut and framing tests, then fixture evidence checks."""
import unittest,copy
import numpy as np
from pathlib import Path
import jsonschema
from cinema import compile_tracks,match_cues,read,axes,project,unpack
from audit import ranges,dynamics
from cues import audio

home=Path(__file__).resolve().parent
config=read(home/'profiles/bars.json')
actor=read(home/'profiles/bentham.json')
schema=read(home/'profiles/plan.schema.json')
cues=read(home/'evidence/cues.json')
class Camera(unittest.TestCase):
    def test_plan(self):
        jsonschema.validate(config,schema)
        for sequence in config['tracks'].values():
            self.assertEqual(sequence[0][2][0][0],1)
            self.assertEqual(sequence[-1][2][-1][0],575)
            for _,_,points in match_cues(sequence,cues['music']):
                self.assertTrue(np.all(np.diff([x[0] for x in points])>0))
                for p in points:self.assertIn(p[-1],config['presets'])
    def test_reject(self):
        invalid=copy.deepcopy(config)
        invalid['tracks']['E'][0][2][1][1]=0
        with self.assertRaises(jsonschema.ValidationError):jsonschema.validate(invalid,schema)
        invalid['tracks']['E'][1][2][0][0]+=3
        with self.assertRaises(ValueError):match_cues(invalid['tracks']['E'],cues['music'])
    def test_beat(self):
        shots=match_cues(config['tracks']['E'],dict(beats=[70],accents=[]))
        self.assertEqual(shots[0][2][-1][0],70)
        self.assertEqual(shots[1][2][0][0],70)
        self.assertEqual(config['tracks']['E'][1][2][0][0],69)
    def test_projection(self):
        r=axes(np.array([[0.,0,0],[30.,-10,20]]))
        loc=np.array([[1,3.,2],[2.,1,3]])
        mm=np.array([48.,77.])
        pos,R,lens,_=unpack(project(loc,r,mm,actor),actor['sensor'])
        for v,w in zip((pos,R,lens),(loc,r,mm)):np.testing.assert_allclose(v,w,atol=1.e-10)
    def test_jump(self):
        self.assertEqual(ranges([0,1,1,0,1]),[[2,3],[5,5]])
        x=np.r_[np.arange(5.),100+np.arange(6.)][:,None]
        self.assertEqual(dynamics(x,np.array([6]))[2][-1],0)
    def test_synthetic(self):
        names=actor['eyes']+actor['body']
        rig={'names':names,'world':np.tile(np.eye(4),(575,4,1,1))}
        rig['cam']=project(np.tile([0.,2.,0.],(575,1)),axes(np.zeros((575,3))),np.full(575,56.),actor)
        def calc(h):
            return compile_tracks(rig,dict(actor,height=h),config,cues['music'])
        a,b,c=calc(1.),calc(1.),calc(2.)
        for k in 'ABCDE':
            np.testing.assert_array_equal(a[k]['P'],b[k]['P'])
            self.assertGreater(a[k]['focus'].min(),0)
            np.testing.assert_allclose(np.linalg.norm(a[k]['quat'],axis=1),1)
            if k in 'CDE':np.testing.assert_allclose(c[k]['loc'],2*a[k]['loc'])
    def test_evidence(self):
        values=read(home/'evidence/metrics.json')
        checks=read(home/'evidence/verify.json')['checks']
        for key in 'ABCDE':
            self.assertEqual(values[key]['frames'],575)
            self.assertEqual(values[key]['face_out']+values[key]['hair_out'],0)
            self.assertGreater(values[key]['stats']['nearest'][0],.1)
            self.assertLess(values[key]['stats']['eye_coc'][-1],.5)
            self.assertEqual(checks[key]['frames'],575)
            self.assertLess(checks[key]['max_clip_matrix_error'],3.e-5)
        self.assertEqual(checks['E']['mesh_exact'],575)
        self.assertGreaterEqual(values['E']['entire'],150)
        self.assertEqual(values['E']['ui_out'],0)
        self.assertLess(values['E']['travel'][2][1],values['A']['travel'][2][1])
if __name__=='__main__':unittest.main()
