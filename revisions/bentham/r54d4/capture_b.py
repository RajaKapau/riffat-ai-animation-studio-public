"""Read approved Rotation B from REC-05. Store measured rig motion only."""
from pathlib import Path
import sys,json,hashlib
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'r54d3')]
from actor import warp,rig,mesh_at,s,b,np
w=Path(sys.argv[-1])
d=Path(b.data.filepath).parent
assert hashlib.sha256(Path(b.data.filepath).read_bytes()).hexdigest()=='9b004742cfc61268cc7ef936f6f30559cb1473799c0e52d83820c55c0dab1bdf'
assert hashlib.sha256((d/'waw 2.wav').read_bytes()).hexdigest()=='5543d76f976edfc8ba7c70b7f8eff56fb305379c278975f9e4fe592da840207b'
spans=json.loads((here.parent/'r54d3/evidence/maps.json').read_text())['B']
assert [x[0] for x in spans]==[61,194,327,446]
assert all(abs(c-a-1800/114.994)<.0001 for a,_,c,_ in spans)
warp(spans,'B')
x=np.load(w.parents[1]/'D3/B.npy','r')
cams=np.load(d/'Release-native.npz')['cams']
pose=[];error=[]
for i in range(575):
    y,c=mesh_at(i+1)
    error.append((np.max(abs(y-x[i])),np.max(abs(c-cams[i]))))
    pose.append(np.array(rig.matrix_world)@np.array([p.matrix for p in rig.pose.bones]))
    if i%100==0:print(i,np.max(error,axis=0),flush=True)
assert np.max(error)<1e-5
np.save(w/'pose.npy',np.array(pose,'f'))
print('B match',np.max(error,axis=0))
