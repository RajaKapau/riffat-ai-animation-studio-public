"""Compute private local FK tracks from a baseline capture for the Blender builder."""
from pathlib import Path
import argparse
import json
import numpy as np
from motion import Take,solve,profile
parser=argparse.ArgumentParser()
parser.add_argument('baseline')
parser.add_argument('out')
parser.add_argument('--character',default='bentham')
parser.add_argument('--motion',default='bars')
parser.add_argument('--custom',help='JSON object overriding parameters of the D motion preset')
args=parser.parse_args()
c=profile(args.character)
m=profile(args.motion)
data=Take(args.baseline,c,m)
assert data.fps==m['fps'] and data.n==m['frame_range'][1]-m['frame_range'][0]+1
dest=Path(args.out)
dest.mkdir(exist_ok=False,parents=True)
def save(key,values):
    result=solve(data,values)
    if key=='A':
        assert not result
        return
    for name,rows in result.items():
        assert len(rows)==data.n and np.isfinite(rows).all()
    np.savez(dest/(key+'.npz'),**result)
for key in 'ABCD':save(key,m['presets'][key])
if args.custom:
    controls=dict(zip(m['parameters'],m['presets']['D'],strict=True))
    change=json.loads(Path(args.custom).read_text())
    if set(change)-controls.keys():raise ValueError('Unknown motion control')
    controls.update(change)
    save('Custom',list(controls.values()))
