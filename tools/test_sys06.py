"""Check public metadata against frozen production inputs without loading Blender."""
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def read(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


STATUS = read("STATUS.json")
ART = read(STATUS["registries"]["artist"])
DEPS = read(STATUS["registries"]["dependencies"])
FINAL = read(ART["profiles"]["artist_controls/v6"])


class StudioContracts(unittest.TestCase):
    def test_versions(self):
        for schema, source in ART["profiles"].items():
            self.assertEqual(read(source)["schema"], schema)
        self.assertIsNone(ART["default_override"])
        path = ROOT / ART["registry"]
        for n in (4, 3, 2, 1):
            registry = read(path)
            self.assertEqual(registry["version"], f"studio_controls/{n}")
            self.assertIsNone(registry["default_override"])
            if n > 1:
                path = path.parent / registry["extends"]
        self.assertNotIn("extends", registry)

    def test_fields(self):
        self.assertEqual(set(FINAL) - set(ART["metadata"]), set(ART["parameters"]))
        for name, spec in ART["parameters"].items():
            self.assertEqual(spec["source"], ART["profiles"][FINAL["schema"]] + "#/" + name)
            for key in "definition version unit range mechanism dependency safe_scope experimental".split():
                self.assertTrue(spec[key], name)
            if spec["dependency"].startswith("revisions/"):
                self.assertTrue((ROOT / spec["dependency"]).is_file())

    def test_production_scope(self):
        self.assertEqual(FINAL["scope"], "production_002_only")
        self.assertEqual(FINAL["engine"], "CYCLES")
        self.assertIn("Cycles Enhanced", FINAL["shader"])
        for key, level in dict(body_size=10, body_shape=6, elastic_flexibility=15,
                               hair_dynamics=7, cloth_dynamics=8, accessory_dynamics=8).items():
            self.assertEqual(FINAL[key]["selected_level"], level)
        self.assertFalse(FINAL["vertical_bounce"]["enabled"])
        self.assertIsNone(FINAL["vertical_bounce"]["selected_level"])
        self.assertEqual(FINAL["rabbit_ear_dynamics"]["increment_from_r1"], 2)
        self.assertEqual(FINAL["thigh_dynamics"]["increment_from_r1"], 1)
        ratios = read(ART["parameters"]["body_size"]["dependency"])["target_volume_ratio"]
        self.assertEqual(FINAL["body_size"]["target_volume_ratio"], ratios["10"])
        self.assertEqual(ratios["10"], 1.5)
        self.assertEqual(STATUS["production_002"]["controls"], ART["profiles"][FINAL["schema"]])

    def test_history(self):
        legacy = ART["legacy"]
        motion = read(legacy["bentham"])["motion"]
        self.assertEqual([motion[k] for k in ("preset", "size", "shape", "vertical_bounce")],
                         ["G30", 7, 1, 3])
        self.assertFalse(read(legacy["opt_in"])["elastic"]["enabled"])
        levels = read("revisions/r4/levels.json")
        self.assertEqual(set(levels), set(map(str, range(1, 21))))
        self.assertEqual(set(read(legacy["driver"])), set(map(str, range(1, 11))))
        for i in range(1, 21):
            self.assertEqual(levels[str(i)]["driver_level"], min(i, 10))
        self.assertEqual(FINAL["elastic_controls"], levels["15"])

    def test_dependency_scopes(self):
        for item in DEPS["items"]:
            for key in "name pin license attribution reason provenance classification".split():
                self.assertTrue(item[key])
            scope = DEPS["scopes"][item["scope"]]
            for key in ("compatibility", "regression_coverage", "fallback"):
                self.assertTrue(scope[key])
            self.assertNotIn(item["name"], ("NatuPy", "symplect3d", "PositionBasedDynamics", "sofa"))
        for name in ("r5", "bentham/r61"):
            lock = ROOT / "revisions" / name / "scripts/requirements.txt"
            pins = {i["name"] + "==" + i["pin"] for i in DEPS["items"] if i["scope"] == name}
            self.assertFalse(set(lock.read_text().splitlines()) - pins)
