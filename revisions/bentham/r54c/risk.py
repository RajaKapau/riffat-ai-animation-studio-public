"""Re-rasterize only the exact inner triangles whose signed sample exceeds 0.05 mm."""
import ctypes as ct,sys,json,numpy as np
from pathlib import Path
w=Path(sys.argv[1]).resolve()
run=ct.CDLL(str(w/'visibility.so')).visible
run.restype=None
def ptr(a):return ct.c_void_p(a.ctypes.data)
t=np.load(w/'geometry.npz')['tri'].astype('i')
loc={tuple(v):i for i,v in enumerate(t.tolist())}
X=np.load(w/'A/mesh.npy','r')
for tag in 'AD':
    q=np.load(w/'D.npz')
    d=np.load(w/f'qc/{tag}-depth0.npz')
    rows=np.array([loc[tuple(a)]for a in d['tri']])
    report=np.zeros((len(X),4),int)
    for f,dep in enumerate(d['depths']):
        if dep.max()<=.05:continue
        x=X[f].copy()
        if tag=='D':x[q['ids']]+=q['delta'][f]
        label=np.zeros(len(t),'i');label[rows[dep>.05]]=1
        for j,deg in enumerate([155,96,-96,0]):
            out=np.zeros((448,448),'i')
            run(ptr(x),len(x),ptr(t),len(t),ptr(label),ct.c_float(deg),448,ptr(out))
            report[f,j]=np.count_nonzero(out)
    np.savetxt(w/f'qc/{tag}-risk.csv',np.c_[np.arange(1,len(X)+1),report],delimiter=',',fmt='%d',header='frame,rear,side,opposite,front',comments='')
    print(tag,(report>0).sum(0),report.sum(0),report.max(0),report.argmax(0)+1,flush=True)
