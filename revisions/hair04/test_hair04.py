"""Small twin ribbons with known perspective views. No external inputs."""
import unittest
import numpy as np
from geometry import groups, describe, rebuild, deform
from alignment import project, raster, align
from optimize import solve, spans


def fixture():
    x=[]
    faces=[]
    for center in (-.045,.045):
        for i in range(21):
            t=i/20
            for side in (-1,1):
                x.append([center+.012*side*(1-.8*t),.013*t*t,.1-.2*t])
            if i:
                a=len(x)-4
                faces.extend([[a,a+2,a+1],[a+1,a+2,a+3]])
    f=np.array(faces)
    e=np.vstack([f[:,[i,(i+1)%3]] for i in range(3)])
    m=dict(x=np.array(x,dtype='f'),faces=f,edges=e,slots=np.zeros(len(f),int))
    cfg=dict(object='Ribbons',head='Head',pivot=[0,0,0],unit=1,slots=[0],face=[],views=[],
             groups=[dict(id=k,patches=['0-'+str(i*42)],region='front',enabled=i==0)
                     for i,k in enumerate(('one','two'))])
    g,_=groups(m,cfg)
    x=rebuild(m,g,{'one':{'tip_mm':[10,5,0]}},1)
    fit=[]
    for i,az in enumerate([0,40,-32]):
        cam=[az,0,128,128,1000,950]
        v=dict(calibrated=True,camera=cam,principal=[128,128],viewport=[256,256],holdout=i==2)
        p=project(x,cam,cfg,v)
        ys=np.arange(145,218,10)
        v['traces']={'one':np.column_stack((ys,spans(p,e[(e<42).all(1)],ys))).tolist()}
        v['tips']={'one':[40,*p[40,:2].tolist()]}
        cfg['views'].append(v)
        fit.append(dict(camera=cam,uncertainty_px=1.5))
    return m,cfg,g,fit


class HairTest(unittest.TestCase):
    def setUp(self):
        self.m,self.c,self.g,self.fit=fixture()

    def test_discovery_and_split(self):
        m,c=self.m,self.c
        c.pop('groups')
        self.assertEqual(len(groups(m,c)[0]),2)
        c['groups']=[dict(id=str(i),region='side',vertices=v) for i,v in enumerate(
            (list(range(20)),list(range(20,84))))]
        self.assertEqual(groups(m,c)[0]['1']['patch_count'],2)
        self.assertIn(19,groups(m,c)[0]['0']['pins'])
        c['groups'][1]['vertices'].append(1)
        with self.assertRaises(ValueError):
            groups(m,c)

    def test_field_and_reset(self):
        a=describe(self.m,self.g['one'])
        for key,value in dict(lift_mm=2,separation_mm=3,rotation_deg=[0,2,0],
                              curve_mm=[1,2,0],thickness=[1.08,1,.97],
                              tip_mm=[4,0,0],sections_mm=np.eye(3)).items():
            p=deform(a,{key:value})
            np.testing.assert_array_equal(p[a['u']==0],a['p'][a['u']==0])
            self.assertGreater(abs(p-a['p']).max(),1e-6)
            np.testing.assert_array_equal(deform(a,{key:value},0),a['p'])
        with self.assertRaises(ValueError):
            deform(a,{'thickness':[-1,1,1]})

    def test_region_off(self):
        g,_=groups(self.m,dict(self.c,regions={'front':False}))
        np.testing.assert_array_equal(rebuild(self.m,g,{'one':{'lift_mm':4}},1),self.m['x'])

    def test_fit(self):
        trial,accepted=solve(self.m,self.c,self.fit,self.g['one'])
        self.assertGreater(trial['B']['held_gain'],1)
        self.assertIn('B',accepted)
        for k in accepted:
            x=rebuild(self.m,self.g,{'one':accepted[k]},1)
            np.testing.assert_array_equal(x[42:],self.m['x'][42:])
            np.testing.assert_array_equal(x,rebuild(self.m,self.g,{'one':accepted[k]},1))

    def test_low_confidence(self):
        self.c['views'][2]['confidence']=0
        self.assertFalse(solve(self.m,self.c,self.fit,self.g['one'])[1])

    def test_no_independent_camera(self):
        for v in self.c['views']:
            v.pop('calibrated')
        self.assertFalse(solve(self.m,self.c,self.fit,self.g['one'])[1])

    def test_no_hair_calibration(self):
        v=dict(self.c['views'][0],points=[[0,2,2]])
        with self.assertRaises(ValueError):
            align(self.m['x'],self.m['faces'],self.m['slots'],self.c,v,np.zeros((256,256),'B'))

    def test_depth(self):
        p=np.array([[0,0,1],[4,0,1],[0,4,1],[0,0,2],[4,0,2],[0,4,2]],float)
        ids=raster(p,np.arange(6).reshape(2,3),np.array([3,7]),(5,5))
        self.assertEqual(ids[1,1],3)
        self.assertEqual(ids[4,4],-1)
