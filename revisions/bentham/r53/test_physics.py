"""Numerical tests and regression checks on recorded R5.3 measurements."""
import csv,json,unittest
from pathlib import Path
import numpy as np
from physics import spring,excitation,delay,level,bounded_response
from guard import window
from fit import edges

home=Path(__file__).resolve().parent
def read(name):return json.loads((home/name).read_text())
cfg=read('profiles/bentham.json')
metrics=read('evidence/metrics.json')
cases=metrics['cases']
b=cfg['bounce']

class Dynamics(unittest.TestCase):
    def test_profile(self):
        import jsonschema
        schema=read('profiles/physics.schema.json')
        jsonschema.Draft202012Validator.check_schema(schema)
        jsonschema.validate(cfg,schema)
        bad=dict(cfg,baseline=dict(cfg['baseline'],Bounce=11))
        with self.assertRaises(jsonschema.ValidationError):jsonschema.validate(bad,schema)
        self.assertEqual(cfg['baseline'],dict(bust_size=7,bust_shape=1,Bounce=4))
        self.assertFalse(any(cfg['presets']['A']))
        self.assertEqual(list(cfg['families']),cfg['parameters'][:5])

    def test_still_pose(self):
        fixed=np.tile(np.eye(4),(80,1,1))
        force=excitation(fixed,b['point'],b,30)
        np.testing.assert_allclose(spring(force,b,30),0,atol=1.e-10)

    def test_decay_and_repeat(self):
        force=np.zeros((170,3))
        force[2:9]=12
        for c in [b,*cfg['families'].values()]:
            x=spring(force,c,30)
            np.testing.assert_array_equal(x,spring(force,c,30))
            self.assertGreater(np.max(x),.0001)
            self.assertTrue((np.max(abs(x),0)<=c['limit']).all())
            self.assertLess(abs(x[-1]).max(),1.e-8)
            self.assertLess(x.min(),0)

    def test_absolute_gain(self):
        ref=np.linspace(-1,1,171).reshape(-1,3)
        values=np.array([level(ref,i,b['ceilings']) for i in range(1,11)])
        np.testing.assert_array_equal(values[0],0)
        np.testing.assert_allclose(values[1],ref)
        self.assertTrue(np.all(np.diff(abs(values),axis=0)>=-1.e-10))
        self.assertTrue((abs(values)<b['ceilings']).all())
        for i in (0,11):
            with self.assertRaises(ValueError):level(ref,i,b['ceilings'])
        limit=level(bounded_response(ref,5*ref,.8,b['ceilings']),4,b['ceilings'])
        self.assertTrue(np.all(np.max(abs(limit),0)<=np.max(abs(values[3]),0)+1.e-8))

    def test_contact_windows(self):
        flags=np.zeros(13,bool)
        np.testing.assert_array_equal(window(flags,3),0)
        flags[6]=True
        w=window(flags,3)
        self.assertEqual(w[6],1)
        np.testing.assert_array_equal(w,w[::-1])
        self.assertTrue(np.all(w[:4]==0))
        y=np.zeros((12,3));y[2]=1
        self.assertEqual(delay(y,2)[:,0].argmax(),4)
        self.assertEqual(len(edges(np.array([[1,2,3],[2,3,4]]))),5)

class Recorded(unittest.TestCase):
    def test_frame_coverage(self):
        with (home/'evidence/frame_qc.csv').open() as f:r=list(csv.DictReader(f))
        for tag in 'ABCD':
            self.assertEqual([int(q['frame']) for q in r if q['version']==tag],list(range(1,576)))
            self.assertEqual(cases[tag]['foot_vertex_count'],1162)
            self.assertGreater(cases[tag]['floor_min'],0)

    def test_levels(self):
        for tag in 'BCD':
            for stat in ('peak','rms'):
                self.assertTrue(np.all(np.asarray(cases[tag]['bounce'][stat])<=np.asarray(cases['A']['bounce'][stat])+1.e-5))
        self.assertLess(cases['D']['bounce']['d3_rms'][2],cases['A']['bounce']['d3_rms'][2])
        self.assertLess(cases['D']['secondary']['hair']['delta_mm']['peak'],5.)

    def test_collisions_and_limits(self):
        self.assertGreater(cases['A']['matched']['peak'],.39)
        self.assertLess(cases['D']['matched']['at94'],.14)
        self.assertLess(cases['D']['matched']['fabric_max'],.20)
        self.assertGreater(cases['D']['matched']['peak'],.20)
        for q in ('skirt_leg','panel_skin','panel_arm'):
            self.assertGreater(cases['A']['contacts'][q]['total'],0)
            self.assertEqual(cases['D']['contacts'][q]['total'],0)
        self.assertGreater(cases['D']['contacts']['bodice_trim']['total'],cases['A']['contacts']['bodice_trim']['total'])
        self.assertGreater(cases['D']['contacts']['hair_face']['total'],0)

    def test_scene(self):
        v=read('evidence/verify.json')
        self.assertEqual(v['static'],read('evidence/r52.json')['static'])
        self.assertEqual(v['files'],28)
        self.assertEqual(v['active'],'R5.3 • D')
        for tag in 'ABCD':
            r=v['actions'][tag]
            self.assertTrue(r['seek'])
            self.assertEqual(r['subframes'],5)
            self.assertEqual(r['checked'],575)
            self.assertEqual(r['exact'],575)

    def test_mp4(self):
        videos=read('evidence/videos.json')
        self.assertEqual(len(videos),8)
        for k,r in videos.items():
            self.assertEqual(r['frames'],90 if k=='Bars-ABCD' else 234)
            self.assertEqual(r['fps'],30)
            self.assertFalse(any(r['panel_offsets']))
            self.assertLess(r['repeat_error'],.1*r['motion_error'])
            if k.startswith('Bars-'):self.assertGreater(r['audio_correlation'],.95)

if __name__=='__main__':unittest.main()
