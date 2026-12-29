import json, subprocess, sys, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
import job


class TestJob(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.base = Path(tmp.name)/'demo'
        subprocess.run([sys.executable,'-IB',job.HERE/'demo.py',cls.base],check=True)

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        for f in self.base.iterdir():
            (self.root/f.name).write_bytes(f.read_bytes())
        self.review = self.root/'review.json'
        self.pin = job.sha(self.review.read_bytes())
        self.out = self.root/'take'

    def blocked(self):
        with patch.object(job,'render') as render:
            with self.assertRaises(ValueError):
                job.job(self.root,self.pin,'take')
            render.assert_not_called()
        self.assertFalse(self.out.exists())

    def test_rights(self):
        doc = json.loads(self.review.read_bytes())
        doc['assets'][1]['internal_allowed'] = False
        self.review.write_text(json.dumps(doc))
        self.pin = job.sha(self.review.read_bytes())
        self.blocked()

    def test_pin(self):
        self.review.write_bytes(self.review.read_bytes()+b' ')
        self.blocked()

    def test_tamper(self):
        for f in [job.MOV,'config.json','bounds.json']:
            p = self.root/f
            original = p.read_bytes()
            p.write_bytes(b'x'+original[1:])
            self.blocked()
            p.write_bytes(original)

    def test_local_and_fresh(self):
        with patch.object(job,'render') as render:
            job.job(self.root,self.pin,'take')
            self.assertEqual(self.out.stat().st_mode & 0o777,0o700)
            for name in ['take','../escape']:
                with self.assertRaises(ValueError):
                    job.job(self.root,self.pin,name)
            render.assert_called_once()
