import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent


class TestCLI(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "project"
        self.root.mkdir()
        self.doc = json.loads((HERE / "manifest.json").read_text())
        self.asset = self.doc["assets"][0]
        self.file = self.root / "dusk.txt"
        self.file.write_bytes((HERE / "dusk.txt").read_bytes())

    def expect(self, code, target="local", raw=None):
        manifest = self.root / "manifest.json"
        manifest.write_text(raw or json.dumps(self.doc))
        run = subprocess.run([sys.executable, HERE / "preflight.py", manifest, target],
                             capture_output=True, text=True)
        self.assertEqual(run.returncode, code, run)
        self.assertFalse(run.stderr, run)
        result = json.loads(run.stdout)
        self.assertEqual(result["status"], ["PASS", "HOLD", "ERROR"][code])
        return result

    def test_destinations(self):
        self.assertEqual(self.expect(0), self.expect(0))
        self.expect(0, "repo")
        self.expect(1, "farm")

    def test_missing_file(self):
        self.file.unlink()
        self.expect(2)

    def test_hash(self):
        self.file.write_bytes(b"x" * self.asset["byte_size"])
        self.assertIn("hash mismatch", self.expect(2)["reason"])

    def test_unknown(self):
        for value in ("unknown", "true", 1, None, [], {}):
            self.asset["private_repository_allowed"] = value
            self.expect(1, "repo")
        del self.asset["private_repository_allowed"]
        self.expect(1, "repo")
        self.expect(0)

    def test_conflicts(self):
        self.expect(2, raw=json.dumps(self.doc).replace('"internal_allowed":',
                       '"internal_allowed": false, "internal_allowed":'))
        self.asset["override"] = True
        self.expect(2, "farm")

    def test_unverified(self):
        self.asset["verification_status"] = "pending"
        self.expect(2)
        self.asset["verification_status"] = "verified"
        self.asset["license_checked_at"] = "2026-02-30"
        self.expect(2)

    def test_graph(self):
        child = "dusk-v1"
        for name in ("lighting", "stage"):
            data = name.encode()
            (self.root / name).write_bytes(data)
            self.doc["assets"].append(dict(self.asset, asset_id=name, path=name,
                depends_on=[child], third_party_render_allowed=True,
                sha256=hashlib.sha256(data).hexdigest(), byte_size=len(data)))
            child = name
        self.doc["scene"] = ["stage"]
        self.assertEqual(self.expect(1, "farm")["blocked_by"]["farm"], ["dusk-v1"])
        self.expect(0)
        self.asset["depends_on"] = ["stage"]
        self.assertIn("cycle", self.expect(2)["reason"])
        self.asset["depends_on"] = ["missing"]
        self.assertIn("missing record", self.expect(2)["reason"])

    def test_escape(self):
        outside = self.root.parent / "copy"
        self.file.rename(outside)
        for path in ("../copy", str(outside), "link/copy", "dusk.txt"):
            self.asset["path"] = path
            if path == "link/copy":
                (self.root / "link").symlink_to(self.root.parent)
            if path == "dusk.txt":
                self.file.symlink_to(outside)
            self.expect(2)
