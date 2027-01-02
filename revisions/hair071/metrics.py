"""Displacement in the attachment frame. Keep proxy depth separate from triangle incidence."""
from pathlib import Path
import json,sys
import numpy as np
from full import setup,benchmark,topology,unit
from engine import parameters,capsules
from measure import gap,norm,rms,rigid_residual
from solve import source
from calibration import differences

KEYS=['A','C','C1','C2','C3']
STATIONS=np.array([.10,.25,.50,.75,1.0])


def spans(flags,hz):
    ids=np.flatnonzero(flags)
    runs=np.split(ids,np.flatnonzero(np.diff(ids)>1)+1)
    return dict(samples=len(ids),seconds=len(ids)/hz,longest_s=max(map(len,runs))/hz)


def contacts(p,g,cache,hz):
    r=np.stack([v['bind'] for v in g])
    x=r+cache['guide']
    prop=parameters(g,p,True)[0]
    movable=prop[:,1:,0]>0
    caps=capsules(p,*benchmark(hz,np.array(p['pivot'])))
    depths={}
    for j,c in enumerate(caps.transpose(1,0,2)):
        label=p['capsules'][j][0]
        values=depths.setdefault(label,np.zeros(len(x)))
        for y in (x[:,:,1:],.5*(x[:,:,1:]+x[:,:,:-1])):
            dist=gap(y,c[:,None,None,:])
            excess=np.minimum(dist[0],c[0,6]+prop[:,1:,6])-dist
            values[:]=np.maximum(values,np.where(movable,excess,0).max((1,2)))
    pairs=np.triu_indices(len(g),1)
    left,right=pairs
    for i in range(1,x.shape[2]):
        dist=norm(x[:,left,i]-x[:,right,i])
        excess=np.minimum(dist[0],prop[left,i,6]+prop[right,i,6])-dist
        valid=movable[left,i-1]&movable[right,i-1]
        vals=depths.setdefault('interlock',np.zeros(len(x)))
        vals[:]=np.maximum(vals,np.where(valid,excess,0).max(1))
    return {k:dict(peak_mm=a.max()*1000,**spans(a>1.e-5,hz)) for k,a in depths.items()}


def triangles(rows,key):
    out={}
    for k in rows['0']['static']:
        values=[r[key][k] for r in rows.values()]
        out[k]=dict(rest=rows['0']['static'][k],total_peak=max(z['total'] for z in values),
                    new_peak=max(z['new_vs_pose'] for z in values),
                    new_pair_frames=sum(z['new_vs_pose'] for z in values),
                    net_peak=max(r[key][k]['total']-r['static'][k] for r in rows.values()),
                    **spans([z['new_vs_pose']>0 for z in values],30))
    return out


def sample(u):
    # Interpolate averaged station observations where no vertices land in a 6% window.
    w=np.zeros((len(STATIONS),len(u)))
    for i,s in enumerate(STATIONS):
        use=abs(u-s)<=.030001
        if use.any():
            w[i,use]=1/use.sum()
        else:
            a,b=max(u[u<s]),min(u[u>s])
            w[i,u==a]=(b-s)/(b-a)/(u==a).sum()
            w[i,u==b]=(s-a)/(b-a)/(u==b).sum()
    return w


def strain(x,d,f):
    a,b=np.unique(np.sort(np.concatenate([f[:,[k,k-1]] for k in range(3)]),1),axis=0).T
    length=norm(x[a]-x[b])
    assert length.min()>1e-6
    values=np.empty((len(d),len(a)),dtype='f')
    min_area=np.inf
    for i,y in enumerate(d):
        z=x+y
        values[i]=norm(z[a]-z[b])/length-1
        A,B,C=z[f].transpose(1,0,2)
        v=np.cross(B-A,C-A)
        if not i:
            v0=v
        min_area=min(min_area,np.min((v*v0).sum(1)/(v0*v0).sum(1)))
    return dict(max_extension=values.max(),max_compression=-values.min(),
                abs_p99=np.percentile(abs(values),99),min_signed_area_ratio=min_area)


def motion(g,x,mesh,other,twist):
    out=[]
    trace=[]
    for i,v in enumerate(g):
        use=v['ids']
        u=v['u']
        w=sample(u)
        d=mesh[:,use].astype(float)
        curves=w@(x[use]+d)
        axis=unit(np.diff(curves,axis=1))
        bend=np.degrees(np.arccos(np.clip((axis*axis[0]).sum(-1),-1,1)))
        series=np.sqrt((norm(d)**2)@w.T)*1000
        trace.append((w@d)[:,-1])
        env=norm(d).max(1)*1000
        high=np.flatnonzero(env[102:]>=5)
        nonrigid=rigid_residual(x[use],d)
        out.append(dict(id=v['label'],role=v['role'],pin_max_mm=norm(d[:,u==0]).max()*1000,
            rms_mm=np.sqrt((series**2).mean(0)).tolist(),peak_mm=series.max(0).tolist(),
            after_stop_rms_mm=np.sqrt((series[86:91]**2).mean(0)).tolist(),
            recovery_s=None if env[-1]>=5 else (int(high[-1]+1)/30 if len(high) else 0),
            recovery_rms_mm=rms(d[102:])*1000,nonrigid_mm=nonrigid*1000,
            mean_motion_mm=rms(d)*1000,rate_diff_mm=rms(d-other[:,use])*1000,
            bend_rms_deg=np.sqrt((bend**2).mean(0)).tolist(),
            twist_peak_deg=None if twist is None else np.degrees(abs(twist[:,i]).max())))
    trace=np.stack(trace,axis=1)
    active=[i for i,v in enumerate(g) if v['role'] not in ('braid','scalp')]
    for i in active:
        j=min((j for j in active if i!=j),key=lambda j:norm(g[i]['bind'][0]-g[j]['bind'][0]))
        out[i].update(neighbor=g[j]['label'],tip_relative_rms_mm=rms(trace[:,i]-trace[:,j])*1000)
    return out,differences(trace[:,active])


def summarize(root,key):
    p,g,idx,x=setup(root)
    mesh=np.load(root/(key+'120.npy'))
    other=np.load(root/(key+'60.npy'))
    dump=np.load(root/f'{key}120.npz') if key!='A' else None
    stats,disp=motion(g,x,mesh,other,dump['theta'] if dump else None)
    sets={'front':['fringe','temple','side','frame'],'tail':['tail','secondary'],
          'free':['fringe','temple','side','frame','nape','wisp','tail','secondary']}
    means={}
    for k,names in sets.items():
        use=[v for v in stats if v['role'] in names]
        means[k]=dict(count=len(use),rms_mm=np.mean([v['rms_mm'] for v in use],0).tolist(),
                nonrigid_mm=np.mean([v['nonrigid_mm'] for v in use]),
                normalized_nonrigid=sum(v['nonrigid_mm'] for v in use)/sum(v['mean_motion_mm'] for v in use),
                tip_relative_rms_mm=np.mean([v['tip_relative_rms_mm'] for v in use]))
    distances=norm(mesh)*1000
    result=dict(groups=stats,means=means,tip_dispersion=disp,peak_mm=distances.max(),
                end_mm=distances[-1].max(),rate_rms_mm=rms(mesh-other)*1000,
                step_mm=norm(np.diff(mesh,axis=0)).max()*1000,
                strain=strain(x,mesh,topology(root,p,idx)))
    if key!='A':
        if key=='C':
            p,g,_=source(root)
        result['proxy']=contacts(p,g,dump,120)
    return result


def write(path,result):
    path.write_text(json.dumps(result,indent=2,allow_nan=False,default=lambda v:v.item())+'\n')


def compare(root):
    _,g,_,_=setup(root)
    out={}
    for a,b in zip(KEYS[1:],KEYS[2:]):
        d=np.load(root/(a+'120.npy'))-np.load(root/(b+'120.npy'))
        out[a+'_'+b]={}
        for role in sorted(set(v['role'] for v in g)):
            ids=np.concatenate([v['ids'] for v in g if v['role']==role])
            values=norm(d[:,ids])*1000
            out[a+'_'+b][role]=dict(rms_mm=np.sqrt(np.mean(values**2)),
                                      peak_frame=np.argmax(np.mean(values**2,1)))
    return out


def gates(d):
    active=[v for v in d['groups'] if v['role'] not in ('scalp','braid')]
    fixed=[v for v in d['groups'] if v['role'] in ('scalp','braid')]
    return dict(coverage=all(min(v['rms_mm'])>1e-4 for v in active),
                attachment=d['evaluated_root_mm']<.02 and all(v['pin_max_mm']==0 for v in active),
                protected=all(max(v['rms_mm'])==0 for v in fixed),
                mesh=d['strain']['min_signed_area_ratio']>0,
                eyes=d['triangle_counts']['eyes']['new_peak']==0,
                deterministic=d['solve']['deterministic'],
                reload=d['reload']['peak_mm']<.02 and all(d['reload'][k] for k in
                       ('graphs','weights','rig','attrs')))


def combine(root,rendered=True):
    def read(file):
        return json.loads((root/file).read_text())
    rows=read('surface.json')
    old=read('parent.json')
    assert len(rows)==121
    report=dict(stations=STATIONS.tolist(),audit=read('audit.json'),settling=read('settle.json'),calibration=read('calibration.json'),
                triangle_series=rows,pairwise=compare(root),frames=121,solver_hz=[60,120],bake_fps=30)
    for k in KEYS:
        prev=k in ['A','C']
        d=read(k+'-metrics.json')
        d['triangle_counts']=triangles(old['surface'] if prev else rows,k)
        if not prev:
            d['reload']=read(k+'-reload.json')
            d['solve']=read(k+'-solve.json')
            d['evaluated_root_mm']=max(row[k]['root_mm'] for row in rows.values())
            d['gates']=gates(d)
        if rendered:
            shots=[json.loads((root/k/f'{i:03}.json').read_text()) for i in range(121)]
            d['cycles']={label:fn(x[label] for x in shots) for label,fn in
                          [('wall',sum),('cpu',sum),('rss_mib',max)]}
        report[k]=d
    write(root/('QC.json' if rendered else 'engineering.json'),report)


if __name__=='__main__':
    root=Path(sys.argv[1])
    for key in sys.argv[2:]:
        if key in ('combine','engineering'):
            combine(root,key=='combine')
        else:
            d=summarize(root,key)
            write(root/(key+'-metrics.json'),d)
            print(key,d['means']['free'],flush=True)
