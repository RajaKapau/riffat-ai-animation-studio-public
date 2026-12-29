"""Compare measured angular velocities along chains in uninterrupted dance segments."""
from pathlib import Path
import sys,numpy as np,json
from dynamics import paths
from audit import steady
def lag(x,y,mask,maxlag):
    values=[]
    for k in range(-maxlag,maxlag+1):
        i=np.arange(maxlag,len(mask)-maxlag)
        i=i[mask[i]&mask[i+k]]
        a=x[i].flatten();b=y[i+k].flatten()
        den=np.linalg.norm(a)*np.linalg.norm(b)
        values.append(float(a@b/den) if den>1.e-10 else 0.)
    return dict(lag=int(np.argmax(values)-maxlag) if max(values)>0 else None,
                correlation=round(max(values),4),at_zero=round(values[maxlag],4))
def analyse(folder,cfg):
    g=dict(np.load(folder/'geometry.npz'))
    baseline=np.load(folder/'A/poses.npz')['rot'].astype(float)
    report={}
    for tag in 'BCD':
        p=dict(np.load(folder/'plans'/(tag+'.npz')))
        ids=p['ids']
        steps=np.diff(np.einsum('ibc,fic->fib',g['rest'][ids,:3,:3],p['delta']),axis=0)
        steady_frames=steady(len(baseline),cfg['audit']['stable'])
        valid=steady_frames[:-1]&steady_frames[1:]
        lookup={n:i for i,n in enumerate(ids)}
        scores=report[tag]={}
        for key in sorted(set(p['family'])):
            chains=paths(g['parent'],ids[p['family']==key])
            pairs=[(lookup[c[0]],lookup[c[-1]]) for i,c in chains.items() if len(c)>1 and i not in set(g['parent'][list(chains)])]
            if not pairs:continue
            a,b=np.array(pairs).T
            scores[key]=lag(steps[:,a],steps[:,b],valid,6)
    return report
if __name__=='__main__':
    folder=Path(sys.argv[1])
    cfg=json.loads((Path(__file__).parent/'profiles/bentham.json').read_text())
    (folder/'qc/lag.json').write_text(json.dumps(analyse(folder,cfg),indent=2)+'\n')
