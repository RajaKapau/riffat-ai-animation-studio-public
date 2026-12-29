from pathlib import Path
import sys,json,numpy as np
from timing import read,landmarks,turns
from retime import plan
d,w = map(Path,sys.argv[1:3])
p=read(Path(__file__).resolve().parents[1]/'r54d1/profile.json')
q=read(w/'beats.json')
g=np.load(d/'geometry.npz')
x=np.load(d/'Release.npy','r')
l,r=landmarks(g,x,p['landmarks'][:2])
events=turns(l,r,p)
speed=np.gradient(np.degrees(np.unwrap(np.arctan2(*(r-l)[:,[1,0]].T))))
assert all(any(a<=i<=b for a,b,*_ in events) for i in np.flatnonzero(abs(speed)>p['threshold'])+1)
grid=np.array([b[1]*p['fps']+1 for b in q['beats']])
windows=[t[:2] for t in events]
# Also use measured musical accents, legacy offbeats and pauses as return knots.
cues=read(d.parent/'cues.json')
anchors=sorted(set([*np.rint(grid).astype(int).tolist(),*cues['music']['beats'],
                    *cues['music']['accents'],*cues['motion']['pause'],*cues['motion']['gesture'],
                    *cues['motion']['direction'],*cues['motion']['acceleration'],87,240,350,500]))
data={k:plan(windows,p['fps']*q['period'],v,anchors,len(x)) for k,v in zip('ABC',[.75,1,1.5])}
print(events,data)
(w/'maps.json').write_text(json.dumps(data,indent=2))
