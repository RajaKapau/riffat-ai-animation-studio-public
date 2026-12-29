import numpy as np,json,ctypes as ct,sys,csv
from pathlib import Path
w=Path(sys.argv[1]).resolve()
g=dict(np.load(w/'geometry.npz'));X=np.load(w/'A/mesh.npy','r')
run=ct.CDLL(str(w/'visibility.so')).visible
run.restype=None
def ptr(x):return ct.c_void_p(x.ctypes.data)
cfg=json.loads((Path(__file__).parent/'profiles/cloth.json').read_text())
t=g['tri'].astype('i');label=np.zeros(len(t),'i')
for i,h in enumerate(cfg['layers']):
    a,b=h['inner'];ids=np.arange(a,b+1)
    u=np.sum(((1000*g['base'][t[ids]].mean(1)-h['center'])/h['width'])**2,1)
    label[ids[np.exp(-.5*u)>.21]]=i+1
for tag in sys.argv[2]:
    if tag!='A':o=dict(np.load(w/(tag+'.npz')))
    counts=[]
    for j,v in enumerate(X):
        x=v.copy()
        if tag!='A':x[o['ids']]+=o['delta'][j]
        row=[j+1]
        for deg in ([155,96,-96,0] if tag in 'AD' else [155]):
            output=np.zeros((256,256),'i')
            run(ptr(x),len(x),ptr(t),len(t),ptr(label),ct.c_float(deg),256,ptr(output))
            row.extend(np.bincount(output.ravel(),minlength=3)[1:].tolist())
        counts.append(row)
    np.savetxt(w/'qc'/f'{tag}-visibility.csv',counts,delimiter=',',fmt='%d',header=','.join(['frame']+['rear0','rear1','side0','side1','opposite0','opposite1','front0','front1'][:len(row)-1]),comments='')
    u=np.array(counts)[:,1:]
    print(tag,u.sum(0),(u>0).sum(0),u.max(0),u.argmax(0)+1,flush=True)
