"""Public numerical tests and checks on the recorded, non-geometric regression evidence."""
from pathlib import Path
import json,csv,unittest
import numpy as np
from motion import continuous,two_link,length,turn,profile,runs,solve
d=Path(__file__).parent/'evidence'
def load(n):return json.loads((d/(n+'.json')).read_text())

class TestMotion(unittest.TestCase):
    def test_quaternion(self):
        a=np.array([[1.,0,0,0],[-1.,0,0,0],[0.,1.,0,0],[0.,-1.,0,0]])
        b=continuous(a)
        self.assertTrue(np.all((b[1:]*b[:-1]).sum(1)>=0))
        np.testing.assert_allclose(abs((a*b).sum(1)),1)

    def test_link_lengths(self):
        h=np.array([[0.,0.,1.]]*3)
        k=np.array([[0.,.1,.5]]*3)
        x=np.zeros_like(k)
        H=h+np.array([[0.,0,0],[.02,0,-.035],[0.,0,.4]])
        R1,R2,K,A=two_link(h,k,x,H,x,np.array([[0.,1.,0.]]*3),np.zeros(3))
        np.testing.assert_allclose(H+turn(R1,k-h),K,atol=1.e-7)
        np.testing.assert_allclose(K+turn(R2,x-k),A,atol=1.e-7)
        np.testing.assert_allclose(length(K-H),length(k-h))
        np.testing.assert_allclose(length(A-K),length(x-k))
        np.testing.assert_allclose(A[:2],x[:2],atol=1.e-8)
        self.assertGreater(A[2,2],.36)

    def test_configuration(self):
        m=profile('bars')
        self.assertEqual(len(set(m['parameters'])),len(m['parameters']))
        for v in m['presets'].values():
            self.assertEqual(len(v),len(m['parameters']))
            self.assertTrue(all(0<=p<=1 for p in v))
        fake=type('Zero',(),{'clip':m})()
        self.assertEqual(solve(fake,m['presets']['A']),{})
        self.assertRaises(AssertionError,solve,fake,[2]*len(m['parameters']))
        self.assertEqual(runs([True,True,False,True]),[(0,2),(3,4)])
        self.assertEqual(profile('bentham')['baseline'],dict(bust_size=7,bust_shape=1,Bounce=4))

    def test_unchanged(self):
        s=load('source')
        c=load('check')
        self.assertEqual(s['static'],c['static'])
        self.assertEqual(c['active'],'R5.2 • D')
        self.assertEqual(set(c['actions']),set('ABCD'))
        for tag,q in c['actions'].items():
            self.assertTrue(q['seek'])
            self.assertEqual(q['checked'],575)
        self.assertLess(abs(c['actions']['D']['strain']-s['actions']['A']['strain']),.003)

    def test_575(self):
        m=load('metrics')
        for key in 'ABCD':
            p=m[key]
            self.assertTrue(p['finite'])
            self.assertEqual(p['frames'],575)
            self.assertEqual(p['penetrating_frames'],0)
            for item,f in p['matches'].items():
                if item!='all_bone_matrices':self.assertEqual(f,575)
            self.assertLess(p['root_mm'],.001)
            self.assertLess(p['segment_peak_length_change_mm'],.005)
            self.assertLess(p['turn_max_delta_mm'],.001)
            self.assertLess(p['head_world_orientation_deg']['max'],.001)
            self.assertLess(max(p['face_abs_ndc']),1.)
            self.assertGreater(p['wrist_vel_corr'],.99)
            self.assertTrue(all(v['new_over90']==0 for v in p['tracking'].values()))
        with (d/'sequence.csv').open() as f:rows=list(csv.DictReader(f))
        for k in 'ABCD':
            self.assertEqual([int(r['frame']) for r in rows if r['version']==k],list(range(1,576)))

    def test_contact(self):
        m=load('metrics')
        for side in 'LR':
            def foot(tag):return m[tag]['foot'][side]
            self.assertLess(foot('D')['slip_mm_frame']['mean'],foot('A')['slip_mm_frame']['mean'])
            self.assertEqual(foot('D')['stance_pairs'],foot('A')['stance_pairs'])
            self.assertLess(foot('D')['knee_second_diff']['max'],foot('EarlyD')['knee_second_diff']['max'])
        with (d/'contacts.csv').open() as f:all_rows=list(csv.DictReader(f))
        self.assertEqual(len(all_rows),575*4)
        records=[r for r in all_rows if r['version']=='D']
        self.assertEqual(len(records),575)
        for k in ('panel_skin_new','panel_arm_new','skirt_leg_new'):
            self.assertEqual(sum(int(row[k]) for row in records),0)
        self.assertGreater(sum(int(row['bodice_trim_new']) for row in records),0)

    def test_video_alignment(self):
        data=load('videos')
        self.assertEqual(len(data),8)
        for name,video in data.items():
            self.assertEqual(video['fps'],30)
            if name in ('Front','Side','Bentham-AD'):
                self.assertEqual(video['frames'],575)
                self.assertLess(abs(video['audio_seconds']-575/30),.005)
            if 'offset_peak_vs_A' in video:
                self.assertEqual(video['offset_peak_vs_A'],[0,0,0])
            if 'repeated_pair_error' in video:
                self.assertLess(video['repeated_pair_error'],video['successive_pose_error']/10)

if __name__=='__main__':unittest.main()
