from pathlib import Path
import sys,numpy as np,json,ctypes as ct,csv
d=Path(__file__).parent
w=Path(sys.argv[1]).resolve();g=dict(np.load(w/'geometry.npz'))
cfg=json.loads((d/'profiles/cloth.json').read_text())
t=g['tri'];s=g['slots']
groups=['face','skin','jacket','cloth','legs','headpiece','hair','blade','ribbon','tab','ruffle','inner0','outer0','inner1','outer1']
labels=np.array([0]*6+[1,2,3,4,5,6,6,7,7])[s]
v,b,a=g['weights'].T
for label,pattern in enumerate(['dyn_belt_b','dyn_belt_a','kilt'],8):
 match=np.char.find(g['names'],pattern)>=0
 strength=np.bincount(v.astype(int),weights=a*match[b.astype(int)],minlength=len(g['base']))
 labels[strength[t].mean(1)>.48]=label
for j,l in enumerate(cfg['layers']):
 for k,key in enumerate(['inner','outer']):
    lo,hi=l[key];labels[lo:hi+1]=11+j*2+k
faces=np.c_[t,labels].astype('i')
base=g['base'].astype('f')
weld=np.unique(base,axis=0,return_inverse=True)[1].ravel().astype('i')
moving=(labels>=11).astype('i')
X=np.load(w/'A/mesh.npy','r')
run=ct.CDLL(str(w/'contact.so')).audit
run.restype=None
def ptr(x):return ct.c_void_p(x.ctypes.data)
N=len(groups)
for tag in sys.argv[2]:
    result=np.zeros((len(X),N,N,4))
    only=tag!='A'
    if only:
        q=np.load(w/(tag+'.npz'))
        assert np.isin(q['ids'],t[labels>=11]).all()
    for f in range(0,len(X),50):
        x=X[f:f+50].copy()
        if only:x[:,q['ids']]+=q['delta'][f:f+50]
        run(ptr(base),ptr(faces),len(t),ptr(weld),ptr(moving),ptr(x),len(x),x.shape[1],N,int(only),ptr(result[f]))
    if not only:np.save(w/'qc/total.npy',result)
    else:result[:,:11,:11]=np.load(w/'qc/total.npy')[:,:11,:11]
    with open(w/'qc'/f'contacts-{tag}.csv','w') as fp:
        tab=csv.writer(fp);tab.writerow(['group1','group2','frames','pairs','max_proxy_mm','peak_frame','pairs_over_1mm'])
        for i in range(N):
            for j in range(i,N):
                n,h,_,deep=result[:,i,j].T
                tab.writerow([groups[i],groups[j],int(sum(n>0)),int(n.sum()),round(h.max(),4),int(h.argmax()+1) if h.any() else 0,int(deep.sum())])
    np.savez_compressed(w/'qc'/f'pairs-{tag}.npz',groups=groups,data=result)
    print(tag,flush=True)
