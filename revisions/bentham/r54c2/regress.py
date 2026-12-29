"""Check strain of the non-gesture arm, timing, and map all risk frames to the preserved source."""
from pathlib import Path
import numpy as np,json,sys
from observe import regions
from direction import config
def audit(w):
    X,Y=[np.load(w/(t+'.npy'),'r') for t in ('before','after')]
    g=dict(np.load(w/'geometry.npz'))
    times=np.array(json.loads((w/'timeline.json').read_text())['mapping'])
    risk=[75,86,95,107,163,208,209,321,324,332,341,348,349,452,460]
    assert np.all(np.diff(times)>0)
    assert not any(np.any((times>=a)&(times<=b)) for a,b in [(64,78),(191,203),(324,335),(446,457)])
    out={'output_to_source':{i:float(times[i-1])for i in risk},'source_to_nearest_output':{i:int(abs(times-i).argmin())+1 for i in risk},'samples':[]}
    cat,_,_=regions(g,config())
    for k in [2,3,4]:
        t=g['tri'][cat==k]
        a,b=np.unique(np.sort(np.vstack([t[:,[i-1,i]]for i in range(3)])),axis=0).T
        L=np.linalg.norm(g['base'][a]-g['base'][b],axis=1)
        u=L>.001
        for mode,y in [('before',X),('after',Y)]:
            r=np.stack([np.linalg.norm(p[a[u]]-p[b[u]],axis=1)/L[u] for p in y])
            out['samples'].append([k,mode,np.percentile(100*(r-1),[1,50,95,99,100]).round(4).tolist()])
    print(out['samples']);(w/'qc/seams.json').write_text(json.dumps(out,indent=2))
if __name__=='__main__':audit(Path(sys.argv[1]))
