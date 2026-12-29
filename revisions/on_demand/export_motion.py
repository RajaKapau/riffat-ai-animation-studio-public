"""Run inside a verified private base directory with Blender factory startup."""
import json
from pathlib import Path
import runpy

worker = runpy.run_path(str(Path(__file__).with_name('worker.py')))
native = worker['native']
scene = native['load']()
native['check'](scene)
rows = {name:[p.co.y for p in c.keyframe_points]
        for name,c in worker['channels'](scene).items()}
with Path('motion.json').open('x') as dest:
    json.dump(rows,dest,sort_keys=True,separators=(',',':'))
print('Kirana channels',len(rows),'samples',sum(map(len,rows.values())))
