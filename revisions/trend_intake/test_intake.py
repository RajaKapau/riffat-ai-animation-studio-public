import json
import subprocess
import sys
import unittest
from intake import compare, read, unique


class Intake(unittest.TestCase):
    def setUp(self):
        self.a,self.b,self.r=map(read,['before.json','after.json','registry.json'])
        self.asset=self.r['assets'][0]

    def rows(self):
        return compare(self.a,self.b,self.r)['rows']

    def test_cli(self):
        cmd=[sys.executable,'intake.py','before.json','after.json']
        self.assertEqual(json.loads(subprocess.check_output(cmd))['rows'][0]['per_hour'],18)
        bad=subprocess.run(cmd[:2]+cmd[2:][::-1],capture_output=True)
        self.assertEqual((bad.returncode,bad.stdout),(2,b''))

    def test_counters(self):
        self.assertEqual([x['delta'] for x in self.rows()],[36,None,None,None])
        del self.a['items'][1]['counter']
        self.assertEqual([x['per_hour'] for x in self.rows()],[18,None,None,None])
        self.assertEqual([x['present'] for x in self.rows()][2:],[[True,False],[False,True]])

    def test_mismatch(self):
        for k,v in dict(metric='likes',provider='other',scope='all',region='US',synthetic=False,
                        utc=self.a['utc'],approved_manual=False).items():
            with self.subTest(k=k),self.assertRaises(ValueError):
                compare(self.a,{**self.b,k:v})

    def test_invalid_data(self):
        for k,v in [('counter',True),('counter',-1),('counter',2.5),('source_url','ftp://bad'),
                    ('source_url','https://example.invalid/other'),('trend_id','B'),('rights','OK')]:
            with self.subTest(k=k),self.assertRaises(ValueError):
                compare(self.a,{**self.b,'items':[{**self.b['items'][0],k:v},self.b['items'][1]]})
        with self.assertRaises(ValueError):
            unique([('x',1),('x',2)])

    def test_utc(self):
        for ts in ('2026-01-01T12:00:00','2026-02-30T12:00:00Z','2026-01-01T12:00:00+07:00'):
            with self.assertRaises(ValueError):
                compare(self.a,{**self.b,'utc':ts})

    def test_hold(self):
        self.b['items'][0]['counter']=10**15
        row=self.rows()[0]
        self.assertEqual(row['trend_rights'],'HOLD')
        self.assertEqual(row['linked_assets'][0]['status'],'HOLD')
        self.asset['status']='REVIEWED'
        with self.assertRaises(ValueError):
            self.rows()

    def test_separate_review(self):
        self.asset.update(status='REVIEWED',reviewer='fixture-review',submitted_by='fixture-maker',
                          reviewed_utc=self.b['utc'],evidence_url='https://example.invalid/review',
                          sha256='f'*64,destinations=['test-only'])
        row=self.rows()[0]
        self.assertFalse(row['linked_assets'][0]['automatic_permission'])
        self.assertEqual(row['trend_rights'],'HOLD')
        for k,v in [('reviewer','fixture-maker'),('destinations',[]),('attribution',''),('asset_id','A'),
                    ('trend_id','unlinked'),('sha256','invalid')]:
            with self.subTest(k=k),self.assertRaises(ValueError):
                compare(self.a,self.b,{**self.r,'assets':[{**self.asset,k:v}]})
