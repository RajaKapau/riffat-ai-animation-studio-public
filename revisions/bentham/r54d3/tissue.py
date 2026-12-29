"""Fit two independent additive surface actions over unretimed D2."""
from pathlib import Path
import sys,json,numpy as np
from scipy.spatial import cKDTree
from soft import smooth,skin_delta
from elastic import fields,excite,constrain
d,w=map(Path,sys.argv[1:3])
profile=json.loads((Path(__file__).resolve().parents[1]/'r54d2/soft_profile.json').read_text())
g=dict(np.load(d/'geometry.npz'));q=np.load(d/'surface.npz')
M=np.load(d/'A-native.npz')['pose'].astype(float)
carrier=M[:,profile['carrier']]@np.linalg.inv(g['rest'][profile['carrier']])
rot=carrier[:,:3,:3]
ids,p=q['ids'],q['p']
X=np.load(d/'Release.npy','r')
world=X[:,ids]
x=(world-carrier[:,None,:3,3])@rot
tri=g['tri']
faces=tri[np.isin(tri,ids).any(1)]
roi,t=np.unique(faces,return_inverse=True);t=t.reshape(-1,3)
edges=np.unique(np.sort(np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[0,2]]]),axis=1),axis=0)
ref=(X[:,roi]-carrier[:,None,:3,3])@rot
ind=np.searchsorted(roi,ids)
other=np.setdiff1d(np.arange(len(roi)),ind)
boundary=smooth(cKDTree(ref.mean(0)[other]).query(p)[0]/.032)
basis=fields(p,boundary,profile['depth_m'],profile['half_center_m'],profile['half_width_m'])
def skin(delta):
    return skin_delta(delta.copy(),ids,g['weights'],M,g['rest'])@rot
signal=x[:,q['outer']].mean(1)
data=dict(ids=ids,basis=.04*basis)
for tag,hz,damping,gain in [('E',4.2,.76,.92),('F',3.45,.64,1.48)]:
    co=excite(signal,carrier,30,q['proximity'],hz,damping,gain)
    co,y=constrain(x,basis,co,skin,ind,ref,edges)
    data[tag]=co/.04
    assert abs(data[tag]).max()<1
    print(tag,'mm',np.percentile(np.linalg.norm(y,axis=2)*1000,[50,95,99,100]),flush=True)
    np.save(w/(tag+'-predicted.npy'),world+y@rot.transpose(0,2,1))
np.savez_compressed(w/'elastic.npz',**data)
