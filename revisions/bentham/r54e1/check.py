"""Compare matched native meshes with unchanged camera. D4 shell and expanded Lift support."""
import sys,json,numpy as np
from pathlib import Path
from soft import shell,volume
from history import describe
from fit_f import setup
d,w=map(Path,sys.argv[1:3]);o=w.parent/'R5.4D.4'
g,q,m,_,_,_,_,_,_,_=setup(d,o)
ids=np.load(w/'bounce.npz')['ids']
tri=g['tri']
roi,t=np.unique(tri[np.isin(tri,ids).any(1)],return_inverse=True)
t=t.reshape(-1,3)
edges=np.unique(np.sort(np.vstack([t[:,[0,1]],t[:,[1,2]],t[:,[0,2]]]),axis=1),axis=0)
i,j=edges.T
ix=np.searchsorted(roi,q['ids'])
halves=[sign*q['p'][:,0]>0 for sign in (1,-1)]
caps=[shell(q['p'][side]) for side in halves]
def vol(x):return np.stack([volume(x[:,ix][:,s],t) for s,t in zip(halves,caps)],1)
def lengths(x):return np.linalg.norm(x[:,i]-x[:,j],axis=2)
def normal(x):
    a,b,c=[x[:,i] for i in t.T]
    return np.cross(b-a,c-a)
def load(p):
    return (np.load(p,'r')[:,roi]-m[:,None,:3,3])@m[:,:3,:3]
result={}
for k in ['G','H']:
    ref=load(o/(k+'.npy'))
    v=vol(ref);orig=describe(ref[:,ix],q['outer'])
    prev=0
    before=lengths(ref)
    valid=before.min(0)>.001
    for l in ['30','35']:
        tag=k+l
        x=load(w/(tag+'.npy'))
        r=describe(x[:,ix],q['outer'])
        z=r['center']['rms'][2]
        assert prev<z<orig['center']['rms'][2]
        prev=z
        xy=abs(np.array(r['center']['rms'][:2])-orig['center']['rms'][:2])
        strain=100*abs(lengths(x)[:,valid]/before[:,valid]-1)
        r['peak_strain_pct']=float(strain.max())
        r['peak_frame']=int(strain.max(1).argmax()+1)
        r['p99_strain_pct']=float(np.percentile(strain,99))
        r['volume_pct']=float(100*abs(vol(x)/v-1).max())
        r['inversions']=int(((normal(x)*normal(ref)).sum(-1)<=0).sum())
        r['native_error']=json.loads((w/(tag+'-native.json')).read_text())
        r['xyz_delta_rms_mm']=(np.array(r['center']['rms'][:3])-orig['center']['rms'][:3]).tolist()
        r['attachment_m']=float(abs((x-ref)[:,np.isin(roi,ids,invert=True)]).max())
        if (w/f'audit-{tag}.npz').exists():
            a=np.load(w/f'audit-{tag}.npz')
            vis=a['arm'][:,3]>0
            refvis=np.load(o/('audit-'+k+'.npz'))['arm'][:,3]>0
            r.update(visible_frames=int(vis.sum()),new_visible=(np.where(vis&~refvis)[0]+1).tolist(),
                     body_costume=int(a['contacts'][:,1,[2,3,18],0].sum()))
        print(tag,r,flush=True)
        result[tag]=r
        assert r['inversions']==0 and r['attachment_m']<1.e-5 and not r['new_visible']
        assert r['volume_pct']<.05 and r['peak_strain_pct']<30
        assert xy.max()<.05 and max(r['native_error'])<1.e-5
(w/'bounce-qc.json').write_text(json.dumps(result,indent=2))
