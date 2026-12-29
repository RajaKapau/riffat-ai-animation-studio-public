"""Full timeline arm contact and relative edge audit for H1 clearance."""
from pathlib import Path
import sys, ctypes as ct, json
import numpy as np
from h1 import apply_delta
d = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(d/'r54c1'))
from direction import config
from observe import regions, ptr
w = Path(sys.argv[1]).resolve()
g = dict(np.load(w/'geometry.npz'))
base = g['base']
classes = regions(g,config())[0]
t,s = g['tri'],g['slots']
labels = np.array([0]*6+[1,2,3,4,5,6,6,7,7])[s]
v,b,a = g['weights'].T
for label,pattern in enumerate(['dyn_belt_b','dyn_belt_a','kilt'],8):
    match = np.char.find(g['names'],pattern)>=0
    strength = np.bincount(v.astype(int),weights=a*match[b.astype(int)],minlength=len(base))
    labels[strength[t].mean(1)>.48] = label
cfg = json.loads((d/'r54c/profiles/cloth.json').read_text())
for j,l in enumerate(cfg['layers']):
    for k,key in enumerate(['inner','outer']):
        lo,hi = l[key]
        labels[lo:hi+1] = 11+j*2+k
for k in range(2,5):
    labels[(classes==k)&(labels<5)] = 13+k
labels[(s==7)&(labels==2)&(base[t,2].mean(1)>1.20)&(abs(base[t,0].mean(1))<.118)&(base[t,1].mean(1)<-.115)] = 18
faces = np.ascontiguousarray(np.c_[t,labels],'i')
weld = np.unique(base,axis=0,return_inverse=True)[1].ravel().astype('i')
ids = np.load(w/'h1-rotation.npz')['ids']
moving = np.isin(t,ids).any(1).astype('i')
run = ct.CDLL(str(w/'contact.so')).audit
run.restype = None
x = np.load(w/'A.npy','c')
apply_delta(x,w)
res = np.zeros((len(x),19,19,4))
run(ptr(base),ptr(faces),len(t),ptr(weld),ptr(moving),ptr(x),len(x),len(base),19,1,ptr(res))
np.savez(w/'qc/h1-focused.npz',data=res)
for i,j in zip(*np.where(res[:,:,:,0].sum(0)>0)):
    n,h,_,n1 = res[:,i,j].T
    print(i,j,int(n.sum()),int((n>0).sum()),h.max(),h.argmax()+1,int(n1.sum()),flush=True)
# Compare edge strain and local orientation against the active D1 mesh, frame by frame.
old = np.load(w/'A.npy','r')
tri = t[moving>0]
edges = np.sort(np.vstack([tri[:,[j-1,j]] for j in range(3)]),axis=1)
a,b = np.unique(edges,axis=0).T
def length(y):
    return np.linalg.norm(y[a]-y[b],axis=1)
def normal(y):
    return np.cross(y[tri[:,1]]-y[tri[:,0]],y[tri[:,2]]-y[tri[:,0]])
samples = []
for src,dst in zip(old,x):
    n = normal(src)
    prod = np.einsum('ij,ij->i',n,normal(dst))
    ref = length(src)
    good = ref>.001
    strain = abs(length(dst)[good]/ref[good]-1)*100
    samples.append([sum(prod<0),*np.percentile(strain,[95,99,99.9,100])])
arr = np.array(samples)
print('orientation',arr[:,0].sum(),'max strain percent per frame p95,p99,p99.9,max',arr[:,1:].max(0))
np.savetxt(w/'qc/h1-strain.csv',arr,delimiter=',',header='normal_turn_over_90,p95,p99,p999,max')
