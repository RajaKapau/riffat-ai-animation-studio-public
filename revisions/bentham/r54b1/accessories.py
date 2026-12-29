"""Compare absolute motion in attachment space and strain on the animated surface."""
import numpy as np, re, json, sys
from pathlib import Path
from hair import stable, profile
from strain import edges
from guides import propagate
from dynamics import spring,lagged
def norm(x):return np.linalg.norm(x,axis=-1)
def fmt(x):return round(float(x),4)
def study(w,o):
    g=dict(np.load(w/'geometry.npz'))
    names=g['names'].tolist()
    cfg=profile(o/'profiles/bentham.json')
    c=profile(Path(__file__).parent/'profiles/bentham.json')
    valid=stable(575,c['stable'])
    root=np.load(w/'A/poses.npz')['root']
    v,b,wt=g['weights'].T
    e=np.unique(edges(g['tri'][np.isin(g['slots'],[7,8])]),axis=0)
    e=e[norm(g['base'][e[:,0]]-g['base'][e[:,1]])>=.0005]
    stress=cfg['checks']['stress_edge']
    a=np.load(w/'A/mesh.npy','r')
    other=np.load(w/'E/mesh.npy','r')
    slots=np.unique(e)
    for t in 'BCD':
        x=np.load(w/t/'mesh.npy','r')
        for i in range(0,575,30):
            assert np.array_equal(x[i:i+30,slots],other[i:i+30,slots])
    assert np.array_equal(a[:,stress],other[:,stress])
    result={'edges':len(e),'same_cloth_BCDE':True,'stress_pair':stress,'stress_pair_unchanged':True}
    def lengths(x):
        return 1000*np.concatenate([norm(x[i:i+16,e[:,0]]-x[i:i+16,e[:,1]]) for i in range(0,575,16)])
    l=lengths(a)
    change=lengths(other)-l
    ratio=abs(change)*100/np.maximum(.5,l)
    i,j=np.unravel_index(ratio.argmax(),ratio.shape)
    result.update(peak_change_pct=fmt(ratio[i,j]),frame=int(i+1),p999_pct=fmt(np.percentile(ratio,99.9)),max_delta_mm=fmt(abs(change).max()))
    for tag in 'AE':
        result[tag]={}
        mats=np.load(w/tag/'poses.npz')['mats']
        for key,(pattern,bone) in cfg['audit']['sets'].items():
            if bone==c['head']:continue
            hit=np.isin(b,[i for i,name in enumerate(names) if re.match(pattern,name)])
            ids=np.flatnonzero(np.bincount(v[hit].astype(int),weights=wt[hit])>.5)
            M=root@mats[:,names.index(bone)]
            u=((a if tag=='A' else other)[:,ids]-M[:,None,:3,3])@np.linalg.inv(M[:,:3,:3]).transpose(0,2,1)*1000
            delta=norm(u-np.median(u,axis=0))
            result[tag][key]=dict(vertices=len(ids),stable_p95_mm=fmt(np.percentile(delta[valid],95)),
                                mean_mm=fmt(delta[valid].mean()),jerk95=fmt(np.percentile(norm(np.diff(u,n=3,axis=0)),95)))
    result['impulse']={}
    for tag,p in c['presets'].items():
        signal=np.zeros((120,1,1));signal[2]=1.
        y=propagate(signal,np.array([p['hz']]),np.array([p['damp']]),p['lag'],c['levels'],p['mode'],c['fps'])[:,0,-1,0]
        result['impulse'][tag]=dict(peak=int(np.argmax(y)-2),recovery=int(np.flatnonzero(abs(y)>.05*y.max())[-1]-1),
                                    overshoot=fmt(-y.min()/y.max()))
    (w/'qc/trim.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
if __name__=='__main__':study(*map(Path,sys.argv[1:]))
