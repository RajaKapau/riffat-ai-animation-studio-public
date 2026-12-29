"""Evaluate every native Blender frame and compare to B and predicted local motion."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from activate import *
w=Path(sys.argv[-2]);tag=sys.argv[-1];d=Path(b.data.filepath).parent
ids=install(w,tag)
other=np.setdiff1d(np.arange(len(actor.data.vertices)),ids)
X=np.load(w.parents[1]/'D3/B.npy','r')
cam=np.load(d/'Release-native.npz')['cams']
pred=np.load(w/(tag+'-local.npy'),'r')
M=np.load(w/'pose.npy','r')[:,6].astype(float)@np.linalg.inv(np.load(d/'geometry.npz')['rest'][6])
Y=np.lib.format.open_memmap(w/(tag+'.npy'),'w+',dtype='f',shape=X.shape)
errs=[]
for i in range(575):
    v,c=mesh_at(i+1)
    Y[i]=v
    local=(v[ids]-M[i,:3,3])@M[i,:3,:3]
    errs.append([abs(cam[i]-c).max(),abs(X[i,other]-v[other]).max(),abs(pred[i]-local).max()])
    if i%100==0:print(tag,i,np.max(errs,axis=0),flush=True)
Y.flush()
assert np.max(errs)<1e-5
info=dict(zip(['camera','outside_m','local_m'],np.max(errs,axis=0).tolist()))
(w/(tag+'-native.json')).write_text(json.dumps(info))
print(info)
