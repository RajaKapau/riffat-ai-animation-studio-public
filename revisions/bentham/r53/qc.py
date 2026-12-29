"""All-frame QC. Read private snapshots and export only aggregate and frame-level measurements."""
import numpy as np,json,csv,re,sys
from pathlib import Path
from physics import spring,excitation,level
from fit import norm,edges

root=Path(__file__).resolve().parent
cfg=json.loads((root/'profiles/bentham.json').read_text())
work,dest=map(Path,sys.argv[1:3])
dest.mkdir(exist_ok=True,parents=True)
def data(path):return dict(np.load(work/path))
def view(path):return np.load(work/path,mmap_mode='r')
d=data('raw/data.npz');p=data('raw/poses.npz')
raw=view('A/mesh.npy')
rig=data('A/rig.npz')
n=len(raw)
fps=int(rig['fps'])
v=d['base'];t=d['tri'];slots=d['slots']
sel=t[np.any(d['size'][t]!=0,axis=(1,2))]
e=edges(sel)
pair=np.flatnonzero((e==cfg['checks']['stress_edge']).all(1)).item()
main=np.isin(e[:,0],np.unique(t[slots==cfg['checks']['fabric']]))
def lengths(x,index):
    return np.stack([norm(f[index[:,0]]-f[index[:,1]]) for f in x])
L0=lengths(view('raw/five.npy'),e)
names=d['names'].tolist()
def rms(x):return np.sqrt(np.mean(x**2,axis=0))
def report(array):
    return {k:float(i) for k,i in zip(('mean','p95','peak'),[array.mean(),np.percentile(array,95),array.max(initial=0)])}
def amplitude(x):
    return dict(rms=rms(x).tolist(),peak=np.max(abs(x),axis=0).tolist(),
                d2_rms=rms(np.diff(x,axis=0,n=2)).tolist(),d3_rms=rms(np.diff(x,axis=0,n=3)).tolist())
models={}
for group,c in [*cfg['families'].items(),('bounce',cfg['bounce'])]:
    z=np.zeros((3*fps,3));z[3:6]=2
    response=spring(z,c,fps)
    a=abs(response[:,2])
    models[group]=dict(pulse_peak_lag_frames=int(a.argmax()-5),recovery_5pct_s=float((np.flatnonzero(a>a.max()*.05)[-1]-5)/fps),
         reverse_lobe_percent=float(-100*response[:,2].min()/a.max()))
contact0=data('A/contacts.npz')
def contact_rows(matches):
    out={};fields={}
    for region,h in matches.items():
        x=contact0[region]
        def codes(a):
            return ((a[:,0].astype('i8')*len(t)+a[:,1].astype('i8'))*len(t)+a[:,2].astype('i8'))
        new=~np.isin(codes(h),codes(x))
        counts=np.bincount(h[:,0].astype(int),minlength=n+1)[1:]
        peak=np.zeros(n)
        np.maximum.at(peak,h[:,0].astype(int)-1,h[:,3])
        fields[region]=counts
        fields[region+'_cut_mm']=peak
        _,occ=np.unique(codes(h)%(len(t)**2),return_counts=True)
        out[region]=dict(total=len(h),frames=int(np.sum(counts>0)),over_half_mm=int(sum(h[:,3]>.5)),over_mm=int(sum(h[:,3]>1)),
            deepest_proxy_mm=float(peak.max()),max_frame=int(peak.argmax()+1) if len(h) else None,
            added=int(new.sum()),added_over_mm=int((new&(h[:,3]>1)).sum()),persistent_pairs=int(sum(occ>.90*n)),
            persistent_hits=int(sum(occ[occ>.90*n])),active_pairs=len(occ),integral_mm=float(h[:,3].sum()))
    return out,fields

def strain(length,ref):
    assert ref.min()>1.e-5
    delta=length/ref-1
    absd=abs(delta)
    j,k=np.unravel_index(absd.argmax(),absd.shape)
    return dict(peak=float(absd[j,k]),peak_at=int(j+1),edge=e[k].tolist(),over20=int((absd>.2).sum()),
        over30=int((absd>.3).sum()),at94=float(delta[93,pair]),peak94=float(absd[93].max()),fabric_max=float(absd[:,main].max()),
        max_compression=float(delta.min()),p99=float(np.percentile(absd,99))),delta
def correlation(y,x):
    trace=[np.corrcoef(y[7+i:len(y)-7+i],x[7:-7])[0,1] for i in range(-6,7)]
    return dict(lag_samples=int(np.argmax(trace)-6),correlation=float(max(trace)))
c=cfg['bounce']
j=names.index(cfg['roles'][c['anchor']])
force=excitation(p['root']@p['world'][:,j]@np.linalg.inv(d['rest'][j]),c['point'],c,fps)
results=dict(frames=n,fps=fps,edges=len(e),pulse=models,cases={})
header=None
stream=(dest/'frame_qc.csv').open('w')
writer=csv.writer(stream,lineterminator='\n')
for tag,sub in [('A','A'),('D','D'),('B','VB'),('C','VC')]:
    x=view(sub+'/mesh.npy')
    r=data(sub+'/rig.npz')
    values=p['values'] if tag=='A' else view(sub+'/values.npy')
    assert np.array_equal(values[:,:78],p['values'][:,:78])
    assert np.array_equal(values[:,81:89],p['values'][:,81:89])
    assert np.array_equal(r['world'],rig['world'])
    for k in (0,2,4):assert np.array_equal(r['hashes'][:,k],rig['hashes'][:,k])
    counts,fields=contact_rows(data(sub+'/contacts.npz'))
    states=data('plans/'+tag+'.npz')
    body=values[:,78:81]
    assert np.allclose(level(states['bounce'],4,c['ceilings']),body,atol=1.e-6)
    bounce=amplitude(body*np.array(c['limit'])*1000)
    bounce.update(correlation(body[:,2],force[:,2]))
    pos=lengths(x,e)
    ref=L0 if tag=='A' else view('size5-'+tag+'.npy')
    stress,delta=strain(pos,ref)
    fixed,_=strain(pos,L0)
    np.save(work/sub/'strain.npy',delta)
    np.save(work/'fit-edges.npy',e)
    props={'frame':np.arange(1,n+1),'version':[tag]*n,'abs_strain':abs(delta).max(1),'critical':delta[:,pair],
        'over20':(abs(delta)>.2).sum(1),'lift_mm':body[:,2]*c['limit'][2]*1000,**fields}
    if not header:header=list(props);writer.writerow(header)
    assert list(props)==header
    for row in zip(*props.values(),strict=True):
        writer.writerow([round(float(a),7) if isinstance(a,(np.floating,float)) else a for a in row])
    metrics={}
    g,bi,wt=d['weights'].T
    for label,param in cfg['families'].items():
        used=np.array([bool(re.match(param['pattern'],s)) for s in states['names']])
        selbone=np.isin(bi,np.flatnonzero(np.isin(d['names'],states['names'][used])))
        ix=np.unique(g[selbone&(wt>.45)]).astype(int)
        q=states['rot'][used]
        active=np.sqrt(np.sum(np.diff(q,axis=1,n=3)**2,axis=2))
        metrics[label]=dict(bones=int(used.sum()),vertices=len(ix),
             delta_mm=report(norm(x[:,ix]-raw[:,ix])*1000),q3_rms=float(np.sqrt(np.mean(active**2))))
    foot=np.unique(t[(slots==cfg['checks']['leg'])&(v[t,2].mean(1)<.18)])
    assert len(foot)>0 and np.array_equal(x[:,foot],raw[:,foot])
    assert np.isfinite(x).all()
    results['cases'][tag]=dict(contacts=counts,matched=stress,fixed=fixed,secondary=metrics,
        motion_frames=n,foot_vertex_count=len(foot),floor_min=float(x[:,:,2].min()),bounce=bounce)
    print(tag,stress,bounce,flush=True)
    (dest/'metrics.json').write_text(json.dumps(results,indent=2,allow_nan=False)+'\n')
stream.close()
