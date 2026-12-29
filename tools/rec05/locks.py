"""Run inside the recovered Blender file. Reuse the approved R53/B fingerprint code."""
import json
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(os.environ['B']) / 'r54b'))
from scene import arm, mesh, snapshot

work = Path(os.environ['W'])
before = json.loads((work / 'base/static.json').read_text())
fields = ('assets', 'vertices', 'uv', 'topology', 'rest', 'skin', 'materials',
          'world', 'compositor', 'view', 'lamps', 'original_curves', 'physics')
differences = [key for key in fields if snapshot[key] != before[key]]
print('Compared to R53 D', differences, flush=True)
assert not differences
assert len(arm.pose.bones) == 688
assert all(fc.driver.is_valid for fc in mesh.data.shape_keys.animation_data.drivers)
(work / 'd2/qc/locks.json').write_text(json.dumps({k: snapshot[k] for k in fields}, indent=2))
