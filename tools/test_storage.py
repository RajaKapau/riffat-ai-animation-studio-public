import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import storage


class StorageTest(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.repo = Path(temp.name) / "repo"
        self.root = self.repo / "output/storage"
        self.old = self.root / "v1/cache/a.zip"
        self.copy = self.root / "v4/b.zip"
        for path in (self.old, self.copy):
            path.parent.mkdir(parents=True)
            path.write_bytes(b"synthetic")
        (self.repo / "tools").mkdir()
        (self.repo / "tools/storage.py").write_text("# fixture")
        (self.repo / ".gitignore").write_text("/output/\n")
        (self.repo / "STATUS.json").write_text('{"snapshot":"v4","assets":{}}')
        self.policy = dict(active="v4", previous=["v3", "v2", "v1"], keep_previous=2,
                           protected=[], unreproducible=[], disposable={
                               "v1/cache/a.zip": dict(sha256=storage.digest(self.old),
                                                      dependency_free=True, summary="fixture")})
        self.save()
        remote = str(Path(temp.name) / "remote")
        origin = patch.object(storage, "ORIGIN", remote)
        origin.start()
        self.addCleanup(origin.stop)
        self.git("init", "-q", "--bare", remote)
        self.git("init", "-q", "-b", "fixture")
        self.git("remote", "add", "origin", remote)
        self.git("add", ".")
        self.git("commit", "-qm", "saved")
        self.git("push", "-q", "origin", "fixture")

    def git(self, *args):
        subprocess.run(["git", "-c", "user.name=Fixture", "-c",
                        "user.email=fixture@example.invalid", *args],
                       cwd=self.repo, check=True)

    def save(self):
        (self.repo / "tools/storage.json").write_text(json.dumps(self.policy))

    def test_roll_and_dry_run(self):
        r = storage.run(self.repo)
        self.assertIsNone(r["blocked"])
        self.assertEqual([k for k, v in r["checkpoints"].items() if v["retain"]],
                         ["v4", "v3", "v2"])
        self.assertEqual(r["duplicates"], [["v1/cache/a.zip", "v4/b.zip"]])
        self.assertEqual(r["candidates"], {"v1/cache/a.zip": "v4/b.zip"})
        self.assertTrue(self.old.exists())
        self.assertEqual(r["deleted"], [])

    def test_unique(self):
        self.copy.write_bytes(b"different")
        r = storage.run(self.repo, apply=True)
        self.assertIsNone(r["blocked"])
        self.assertEqual(r["protected"]["v1/cache/a.zip"], "last copy")
        self.assertTrue(self.old.exists())

    def test_exceptions(self):
        for field, value in [("protected", ["v1/cache"]), ("unreproducible", ["v1"]),
                             ("disposable", {})]:
            with self.subTest(field=field):
                previous = self.policy[field]
                self.policy[field] = value
                self.save()
                self.assertFalse(storage.run(self.repo)["candidates"])
                self.policy[field] = previous

    def test_recovery_by_content(self):
        asset = dict(sha256=storage.digest(self.old), bytes=9)
        (self.repo / "STATUS.json").write_text(json.dumps(
            dict(snapshot="v4", assets={"scene.zip": asset})))
        r = storage.run(self.repo)
        self.assertEqual(len(r["recovery_matches"]["scene.zip"]), 2)
        self.assertFalse(r["candidates"])
        self.assertTrue(r["blocked"])

    def test_shorter_retention(self):
        self.policy["keep_previous"] = 1
        self.save()
        r = storage.run(self.repo)
        self.assertFalse(r["checkpoints"]["v2"]["retain"])
        self.assertTrue(r["checkpoints"]["v3"]["retain"])

    def test_unpushed(self):
        self.git("commit", "--allow-empty", "-qm", "local only")
        r = storage.run(self.repo, apply=True)
        self.assertEqual(r["blocked"], "remote mismatch")
        self.assertTrue(self.old.exists())

    def test_space(self):
        r = storage.run(self.repo, 10**30, apply=True)
        self.assertFalse(r["space_ok"])
        self.assertTrue(self.old.exists())

    def test_changed_copy(self):
        with patch.object(storage, "verify", side_effect=lambda _: self.copy.write_bytes(b"x")):
            r = storage.run(self.repo, apply=True)
        self.assertIn("changed", r["blocked"])
        self.assertTrue(self.old.exists())

    def test_synthetic_cleanup(self):
        r = storage.run(self.repo, apply=True)
        self.assertEqual(r["deleted"], ["v1/cache/a.zip"])
        self.assertFalse(self.old.exists())
        self.assertEqual(self.copy.read_bytes(), b"synthetic")


if __name__ == "__main__":
    unittest.main()
