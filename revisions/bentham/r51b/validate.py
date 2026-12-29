"""Validate R5.1B evidence against the independently recorded R5.1 animation."""
import csv
import json
import math
import sys
from pathlib import Path

folder, baseline = map(Path, sys.argv[1:])
def read(name):
    return json.loads((folder / name).read_text())

assert read("hashes.json") == json.loads(baseline.read_text())["frame_hashes"]
records = read("invariants.json")
assert records.keys() == {"original", "support", "source", "candidate"}
assert all(rec == records["source"] for rec in records.values())
metrics = read("metrics.json")
assert metrics["boundary_count"] > 0 and metrics["upper_count"] > 0
for filename, key in [("legacy", "Tailoring • Support"), ("current", "Atelier • Upper contour")]:
    spans = read(filename + "_ids.json")
    assert sum(stop-start+1 for start, stop in spans) == metrics[key]["changed"]
with (folder / "motion.csv").open() as stream:
    rows = list(csv.DictReader(stream))
assert [(int(r["frame"]),r["variant"]) for r in rows] == [
    (f,v) for f in range(1,576) for v in "ABCD"]
last = -1
for v in "ABCD":
    m = metrics[v]
    assert m["boundary_max"] == m["max_up"] == 0
    assert m["upper_mean_forward"] > last
    last = m["upper_mean_forward"]
    sample = [r for r in rows if r["variant"] == v]
    for r in sample:
        assert all(math.isfinite(float(x)) for k,x in r.items() if k != "variant")
        for field in ("boundary_max","outside_max","flips","added_skin","removed_skin","added_arm","removed_arm"):
            assert float(r[field]) == 0, (field,r)
    print(v, "samples", len(sample))
    for field in ("max_displacement","strain_p95","strain_max","center_p95"):
        print(field, max(float(r[field]) for r in sample))
    for field in ("panel_skin", "panel_arms"):
        print(field, sum(int(r[field]) for r in sample), "in", sum(int(r[field])>0 for r in sample), "frames")
