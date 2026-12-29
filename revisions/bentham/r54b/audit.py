"""Take an immutable Blender capture. Evaluate carrier-relative displacement and chain activity."""
from pathlib import Path
import csv,json,re,sys
import numpy as np
from dynamics import spring, lagged, paths

def r(x):
    return round(float(x),5)
def norm(x):
    return np.linalg.norm(x,axis=-1)
def p95(x):
    return r(np.percentile(x,95))
def dump(dest,rows):
    with dest.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,rows[0].keys(),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def steady(n,ranges):
    mask=np.zeros(n,bool)
    for a,b in ranges:mask[a-1:b]=True
    return mask

def excursion(mats,parents):
    local=np.linalg.inv(mats[:,np.maximum(parents,0),:3,:3].astype(float))@mats[:,:,:3,:3]
    u,_,vh=np.linalg.svd(local)
    R=u@vh
    def degrees(d):
        return np.rad2deg(2*np.arcsin(np.minimum(1,np.linalg.norm(d,axis=(2,3))/np.sqrt(8))))
    return degrees(R-R[:1]).max(0),degrees(np.diff(R,axis=0))

def hierarchy(g,ids,base):
    """Traverse even unweighted intermediate links and forked paths."""
    idx=set(ids)
    children={}
    for i,j in enumerate(g['parent']):children.setdefault(j,[]).append(i)
    def visit(j,path):
        if j in path:raise ValueError('cycle')
        path=path+[j]
        if j not in children:
            p=[k for k in path if k in idx]
            if p:yield p
        else:
            for c in children[j]:yield from visit(c,path)
    return list(visit(base,[]))

def impulse(stats,fps,steps):
    hz,damp,delay,cap=stats.T
    x=np.zeros((fps*3,len(stats),1))
    x[1]=1
    h=lagged(spring(x,hz,damp,fps,steps),delay)[:,:,0]
    t=h.argmax(0)
    peak=h.max(0)
    zero=np.max(np.where(abs(h)>peak*.05,np.arange(len(h))[:,None],0),axis=0)
    return np.c_[(t-1)/fps,zero/fps,-h.min(0)/peak]

def measure(folder,tag,cfg):
    out=folder/'qc'
    out.mkdir(exist_ok=True)
    g=dict(np.load(folder/'geometry.npz'))
    names=g['names'].tolist()
    base=dict(np.load(folder/'A/poses.npz'))
    P=dict(np.load(folder/tag/'poses.npz'))
    A=np.load(folder/'A/mesh.npy','r')
    X=np.load(folder/tag/'mesh.npy','r')
    plan=dict(np.load(folder/'plans'/((tag if tag!='A' else 'D')+'.npz')))
    controlled=plan['ids']
    other=np.setdiff1d(np.arange(len(names)),controlled)
    for key in ['P','other','root']:assert np.array_equal(base[key],P[key]),key
    assert np.array_equal(base['rot'][:,other],P['rot'][:,other])
    n=len(X)
    assert n==cfg['frames'] and np.isfinite(X).all()
    v,b,w=g['weights'].T
    v,b=v.astype(int),b.astype(int)
    def slot(s):return np.unique(g['tri'][np.isin(g['slots'],s)])
    def indices(p):return np.array([i for i,k in enumerate(names) if re.match(p,k)],int)
    for key in cfg['audit']['freeze_slots']:
        idx=slot(key)
        assert np.array_equal(X[:,idx],A[:,idx]),(tag,key,norm(X[:,idx]-A[:,idx]).max())
    i,j=cfg['checks']['stress_edge']
    assert np.array_equal(A[:,[i,j]],X[:,[i,j]])
    width=np.ptp(g['base'][slot(cfg['checks']['face']),0])*1000
    stable=steady(n,cfg['audit']['stable'])
    result=dict(frames=n,face_width_mm=r(width),fixed_curves_sampled=len(other),fixed_slots=cfg['audit']['freeze_slots'],
                protected_edge=[i,j],mesh_finite=True,subsets={},angles={})
    fps=cfg['fps']
    F=[dict(frame=i+1,steady=int(stable[i])) for i in range(n)]
    for key,(pattern,mountname) in cfg['audit']['sets'].items():
        mount=names.index(mountname)
        hits=np.isin(b,indices(pattern))
        idx=np.flatnonzero(np.bincount(v[hits],weights=w[hits],minlength=X.shape[1])>.5)
        assert len(idx),key
        root=P['root']@P['mats'][:,mount]
        R=root[:,:3,:3]
        t=root[:,None,:3,3]
        x=X[:,idx].astype(float)
        u=(x-t)@np.linalg.inv(R).transpose(0,2,1)*1000
        residual=u-np.median(u,axis=0)
        mm=norm(residual)
        change=norm(x-A[:,idx])*1000
        def screen(x):
            offset=x-np.array(cfg['audit']['cam'])
            return offset[:,:,[0,2]]*np.array([-1,1])*2.6/(2.6-offset[:,:,1:2])
        projected=norm(screen(x)-screen(x-.001*residual@R.transpose(0,2,1)))*1000
        subset=dict(vertices=len(idx),carrier=mountname,p95_mm=p95(mm),steady_p95_mm=p95(mm[stable]),
             peak_mm=r(mm.max()),peak_frame=int(mm.max(1).argmax()+1),added_p95_mm=p95(change[stable]),
             projected_p95_pct_face=r(p95(projected[stable])*100/width),
             steady_peak_frame=int((mm.max(1)*stable).argmax()+1),
             jerk_p95_mm_per_frame3=p95(norm(np.diff(u,n=3,axis=0))),
             return_95_127_p95_mm=p95(norm(u[126]-u[94])),
             median_vector_mm=[r(a) for a in np.median(u[126]-u[94],axis=0)])
        result['subsets'][key]=subset
        for f,y in zip(F,np.percentile(mm,95,axis=1)):f[key+'_mm']=r(y)
    theta,speed=excursion(P['mats'],g['parent'])
    speed*=fps
    ref=names.index(cfg['audit']['hair_root'])
    covered=controlled[np.char.find(g['names'][controlled],'hair')>=0]
    chains=hierarchy(g,covered,ref)
    result.update(hair_weighted=len(covered),active=int((theta[covered]>.01).sum()),paths=len(chains),
        tips=int(sum(theta[ch[-1]]>.01 for ch in chains)))
    mount=names.index(cfg['audit']['head'])
    rel=np.linalg.inv(P['mats'][:,mount].astype(float))[:,None]@P['mats'][:,covered]
    head=rel[:,:,:3,3];tail=head+rel[:,:,:3,1]*g['length'][covered,None]
    lookup={j:i for i,j in enumerate(covered)}
    chains_csv=[]
    for i,ch in enumerate(chains):
        origin=head[:,lookup[ch[0]]]
        end=tail[:,lookup[ch[-1]]]
        def displacement(x):
            return p95(norm(x-np.median(x,axis=0))[stable]*1000)
        chains_csv.append(dict(chain=i+1,route=' > '.join(names[j] for j in ch),root_mm=displacement(origin),
             tip_mm=displacement(end),relative_mm=displacement(end-origin),active=int(theta[ch[-1]]>.01)))
    dump(out/(tag+'-chains.csv'),chains_csv)
    result['median_chain_relative_mm']=r(np.median([z['relative_mm'] for z in chains_csv]))
    rows=[]
    unit=impulse(plan['stats'],fps,cfg['steps'])
    loc=paths(g["parent"],controlled)
    for i,j in enumerate(controlled):
        weights=w[b==j]
        family=plan['family'][i]
        parent=g['parent'][j]
        row=dict(name=names[j],family=family,parent=names[parent],chain_level=len(loc[j]),length_mm=r(g['length'][j]*1000),
                 basis_xyz=' '.join(str(r(a)) for a in g['rest'][j,:3,:3].T.ravel()),vertices=len(weights),
                 majority=int(sum(weights>.5)),weight_mean=r(weights.mean()),weight_max=r(weights.max()),
                 constraints=int(g['constraints'][j]),locked=bool(g['locks'][j].any()),keyed_source=bool(g['keyed'][j]),
                 active=bool(theta[j]>.01),excursion_deg=r(theta[j]),speed_max_deg_s=r(speed[:,j].max()))
        if tag!='A':
            row.update(dict(zip(['hz','damping','lag_frames','added_cap_deg','peak_s','settle5_s','undershoot_ratio'],
                                map(r,[*plan['stats'][i],*unit[i]]))))
        rows.append(row)
    dump(out/(tag+'-bones.csv'),rows)
    for key in sorted(set(plan['family'])):
        f=plan['family']==key
        group=controlled[f]
        stats=dict(controls=len(group),active=int((theta[group]>.01).sum()),p95_deg_s=p95(speed[:,group]),
              max_deg_s=r(speed[:,group].max()),peak_angle_deg=r(theta[group].max()))
        if tag!='A':
            stats.update(dict(impulse_peak_s=r(np.median(unit[f,0])),settle5_s=r(np.median(unit[f,1])),
                              undershoot_pct=r(np.median(unit[f,2])*100),delay_frames=r(np.median(plan['stats'][f,2]))))
        result['angles'][key]=stats
        for frame,y in zip(F,[0,*speed[:,group].max(1)]):frame[key+'_deg_s']=r(y)
    result['contacts']={}
    for name,data in dict(np.load(folder/tag/'contacts.npz')).items():
        assert data.shape==(n,4)
        result['contacts'][name]=dict(pairs=int(data[:,0].sum()),frames=int((data[:,0]>0).sum()),deep_pairs=int(data[:,3].sum()),
                          proxy_max_mm=r(data[:,1].max()),proxy_peak_frame=int(data[:,1].argmax()+1),
                          peak_pairs=int(data[:,0].max()),count_peak_frame=int(data[:,0].argmax()+1))
        for f,values in zip(F,data):
            for suf,x in zip(['_pairs','_proxy_mm','_sum_mm','_above1'],values):f[name+suf]=r(x)
    dump(out/(tag+'-frames.csv'),F)
    (out/(tag+'.json')).write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    print(tag,result['active'],result['tips'],flush=True)
if __name__=='__main__':
    cfg=json.loads((Path(__file__).parent/'profiles/bentham.json').read_text())
    for tag in sys.argv[2]:measure(Path(sys.argv[1]),tag,cfg)
