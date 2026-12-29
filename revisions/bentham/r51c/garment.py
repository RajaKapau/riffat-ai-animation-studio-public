"""Replay archived geometry checks on the R5.1C scene. Run from a full repository checkout."""
from pathlib import Path
import bpy
import json
import runpy
import sys

here = Path(__file__).resolve().parent
archive = here.parent / 'r51b3'
configuration = archive / 'bentham.json'
output = Path(sys.argv[sys.argv.index('--')+1]).resolve()
output.mkdir(exist_ok=False, parents=True)
s = bpy.context.scene
assert s['bust_size'] == 7 and s['Bounce'] == 4 and s['bust_shape'] == 1
assert s.world.get('studio_version') == 'R5.1C'

def audit(path, *args):
    # Both historical audit folders expose a different module named sizing.
    sys.modules.pop('sizing', None)
    path = path.resolve()
    sys.argv = [str(path), '--', str(configuration), *map(str, args)]
    runpy.run_path(str(path), run_name='__main__')

audit(archive / 'stress.py', output / 'stress.json')
audit(here.parent / 'r51b2' / 'layers.py', output / 'layers.csv')
# The historical comparator always starts its sweep at the Level 5 reference.
# Changes only affect this process. Never overwrite the approved file.
s['bust_size'] = 5
s.update_tag()
bpy.context.view_layer.update()
# The archived reference also hashes the original lights. Validate the new rig in
# check.py, and keep the per-frame signatures for garment geometry and motion.
reference = json.loads((archive / 'evidence' / 'ref.json').read_text())
for row in reference.values():
    row.pop('lights')
    assert set(row) == {'camera','bones','mesh','expressions'}
motion_reference = output / 'motion_reference.json'
motion_reference.write_text(json.dumps(reference))
audit(here.parent / 'r51b1' / 'regression.py', output, motion_reference)
for name in ['stress.json', 'layers.csv', 'layers.json', 'mesh.json', 'motion.csv']:
    assert (output / name).read_bytes() == (archive / 'evidence' / name).read_bytes(), name
    print('Matches R5.1B.3', name)
