"""Independent engineering diagnostics, no arbitrary aesthetic pass threshold."""
from pathlib import Path
import sys,numpy as np,json
def summary(m):
    f,v=np.unravel_index(m.argmax(),m.shape)
    return dict(percentiles_50_95_99_max=np.percentile(m,[50,95,99,100]).round(4).tolist(),frame=int(f+1))
def audit(w):
    X,Y=[np.load(w/(k+'.npy'),'r')for k in ('before','after')]
    g=dict(np.load(w/'geometry.npz'));t=g['tri'];x=g['base']
    shot=np.array(json.loads((w/'timeline.json').read_text())['shot'])
    out={};q=np.load(w/'clearance.npz')
    for name,ids in [('left',q['162ids']),('right',q['225ids']),('hem',np.load(w/'patch.npz')['ids'])]:
        result={}
        for label,U in [('before',X[:,ids]),('after',Y[:,ids])]:
            for order in [1,2,3]:
                dif=np.linalg.norm(np.diff(U,axis=0,n=order),axis=2)*1000
                dif[shot[order:]!=shot[:-order]]=0
                result[label+'_diff'+str(order)]=summary(np.vstack([np.zeros((order,len(ids))),dif]))
        out[name]=result
    # Separate rest lengths from changes caused by the new layer.
    for name,mask in [('neck',(g['slots']==6)&(x[t,2].mean(1)>1.45)&(abs(x[t,0].mean(1))<.060)),
                      ('shoulder',(g['slots']==7)&(x[t,2].mean(1)>1.31)&(abs(x[t,0].mean(1))>.088)&(abs(x[t,0].mean(1))<.165))]:
        f=t[mask];a,b=np.unique(np.sort(np.vstack([f[:,[j-1,j]]for j in range(3)])),axis=0).T
        length=np.linalg.norm(x[a]-x[b],axis=1)
        use=length>.001
        def edges(Z):return np.linalg.norm(Z[:,a[use]]-Z[:,b[use]],axis=2)/length[use]
        old,new=edges(X),edges(Y)
        out[name]=dict(before=summary(100*(old-1)),after=summary(100*(new-1)),change=summary(100*abs(old-new)),at_risk={i:float(100*abs(old-new)[i-1].max()) for i in [324,332]})
    print(out['shoulder'],out['neck'],flush=True)
    (w/'qc/local_motion.json').write_text(json.dumps(out,indent=1))
if __name__=='__main__':audit(Path(sys.argv[1]))
