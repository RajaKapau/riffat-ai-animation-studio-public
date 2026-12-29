"""Independent, unique-edge validation on evaluated meshes, all frames."""
import numpy as np,sys,json
from pathlib import Path
from strain import edges
from audit import dump,r
folder=Path(sys.argv[1])
g=dict(np.load(folder/'geometry.npz'))
A=np.load(folder/'A/mesh.npy','r')
t=g['tri']
def length(X,i,j):
    # Avoid materializing a 4D array of gathered vertices.
    v=X[:,i]-X[:,j]
    return np.sqrt(np.einsum('fij,fij->fi',v,v))
if len(sys.argv)>2:
    d=np.load(sys.argv[2])
    assert np.array_equal(d['tri'],t)
    study=np.unique(edges(t[np.any(d['size'][t]!=0,axis=(1,2))]),axis=0)
    np.save(folder/'study.npy',study)
study=np.load(folder/'study.npy')
out={}; per={}
for tag in 'ABCD':
    X=np.load(folder/tag/'mesh.npy','r')
    plan=dict(np.load(folder/'plans/D.npz'))
    h=out[tag]={}
    v,b,w=g['weights'].T
    diff=length(X,*study.T)-length(A,*study.T)
    h['size_region']=dict(edges=len(study),max_change_mm=r(abs(diff).max()*1000))
    print(tag,h['size_region'],flush=True)
    rows=[dict(frame=f+1) for f in range(len(X))]
    areas={'fabric':np.isin(g['slots'],[7,8]),'hair':np.isin(g['slots'],[11,12])}
    for key in sorted(set(plan['family'])):
        mask=np.isin(b,plan['ids'][plan['family']==key])
        areas[key]=np.isin(t,v[mask]).any(1)
    for key,mask in areas.items():
        e=np.unique(edges(t[mask]),axis=0)
        valid=np.linalg.norm(g['base'][e[:,0]]-g['base'][e[:,1]],axis=1)>=.0005
        e=e[valid]
        base=length(A,*e.T)
        current=length(X,*e.T)
        delta=current-base
        ratio=delta/np.maximum(base,.0005)*100
        f,k=np.unravel_index(abs(ratio).argmax(),ratio.shape)
        i,j=np.unravel_index(abs(delta).argmax(),delta.shape)
        med=np.median(current,axis=0)
        spread=abs(current/np.maximum(med,1e-10)-1)[:,med>=.0005]*100
        rmax=np.unravel_index(spread.argmax(),spread.shape)
        tri=np.unique(edges(t[mask]),axis=0)[valid][med>=.0005]
        h[key]=dict(edges=len(e),peak_signed_pct=r(ratio[f,k]),peak_frame=int(f+1),pair=e[k].tolist(),
            peak_delta_mm=r(delta[f,k]*1000),peak_abs_mm=r(abs(delta[i,j])*1000),
            max_mm_frame=int(i+1),p99_9_pct=r(np.percentile(abs(ratio),99.9)),median_ratio_peak_pct=r(spread.max()),
            temporal_frame=int(rmax[0]+1),temporal_pair=tri[rmax[1]].tolist(),temporal_p99_pct=r(np.percentile(spread,99)))
        for row,ratioMax,mm in zip(rows,abs(ratio).max(1),abs(delta).max(1)):
            row[key+'_peak_pct']=r(ratioMax)
            row[key+'_peak_delta_mm']=r(mm*1000)
        print(tag,key,r(ratio[f,k]),flush=True)
    dump(folder/'qc'/(tag+'-strain.csv'),rows)
    (folder/'qc/strain.json').write_text(json.dumps(out,indent=2)+'\n')
