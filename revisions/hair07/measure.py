"""Report mesh measurements in carrier space, with separate raw solver diagnostics."""
from pathlib import Path
import json
import sys

import numpy as np
from calibration import differences,norm
from drive import benchmark
from engine import capsules,parameters,unit
from solve import source


def rms(v):
    return np.sqrt(np.mean(norm(v)**2))


def rigid_residual(x,d):
    # Procrustes fit of an independent proper rigid motion per clump per frame.
    a=x-x.mean(0)
    b=a+d-d.mean(1,keepdims=True)
    u,_,vt=np.linalg.svd(a.T@b)
    u[:,:,2]*=np.linalg.det(u@vt)[:,None]
    return rms(b-a@(u@vt))


def gap(x,c):
    v=x-c[...,:3]
    axis=c[...,3:6]-c[...,:3]
    t=(v*axis).sum(-1)/np.maximum((axis*axis).sum(-1),1e-12)
    return norm(v-np.clip(t,0,1)[...,None]*axis)


def guides(p,g,dump,key,hz):
    r=np.stack([i['bind'] for i in g])
    x=r+dump['guide']
    e=np.diff(x,axis=2)
    degrees=np.rad2deg(np.arccos(np.clip((unit(e)*unit(e[0])).sum(-1),-1,1)))
    q=dump['contacts']
    props=parameters(g,p,key=='C')[0]
    caps=capsules(p,*benchmark(hz,np.array(p['pivot'])))
    worst=np.zeros(len(x))
    for y in (x[:,:,1:],.5*(x[:,:,1:]+x[:,:,:-1])):
        for c in caps.transpose(1,0,2):
            dist=gap(y,c[:,None,None,:])
            limit=np.minimum(dist[0],c[0,6]+props[:,1:,6])
            excess=np.where(props[None,:,1:,0]>0,limit-dist,0)
            worst=np.maximum(worst,excess.max((1,2)))
    return dict(max_extension=float((norm(e)/norm(e[0])-1).max()),max_axis_deg=degrees.max(),
                max_axis_step_deg=np.rad2deg(np.arccos(np.clip(
                    (unit(e[1:])*unit(e[:-1])).sum(-1),-1,1))).max(),
                twist_deg=np.degrees(abs(dump['theta']).max()),corrections=q[:,1:].sum(0).tolist(),
                max_in_solve_mm=q[:,0].max()*1000,post_obstacle_extra_mm=worst.max()*1000,
                post_peak_frame=worst.argmax()*30/hz)


def measure(root):
    def read(name):
        return json.loads((root/(name+'.json')).read_text())
    p,g,idx=source(root)
    mesh=np.load(root/'B-geom.npz')
    x=mesh['x'][idx].astype(float)
    faces=mesh['f'][np.isin(mesh['s'],p['layers'])]
    assert np.isin(faces,idx).all()
    f=np.searchsorted(idx,faces)
    edges=np.unique(np.sort(np.concatenate([f[:,[i,i-1]] for i in range(3)]),axis=1),axis=0)
    a,b=edges.T
    length=norm(x[a]-x[b])
    valid=length>1e-6
    u=np.load(root/'attrs.npz')['root_tip'][idx]
    rows=read('surface')
    assert len(rows)==121
    qc=dict(surface=rows,tangents=read('tangents'),calibration=read('calibration'),dance=read('dance'),
            static_rest=rows['0']['static'],excluded_edges=int(sum(~valid)),units='mm unless labeled')
    for key in 'ABC':
        d=np.load(root/(key+'120.npy')).astype(float)
        d60=np.load(root/(key+'60.npy'))
        assert np.isfinite(d).all() and not d[0].any()
        regs={}
        tips=[]
        err=[]
        for part in g:
            if part['kind'] in ('tail','secondary'):
                ids=part['ids']
                tips.append(d[:,ids[u[ids]>.8]].mean(1))
                err.append(rigid_residual(x[ids],d[:,ids]))
        tips=np.stack(tips,axis=1)
        for k in p['regions']:
            ids=np.concatenate([i['ids'] for i in g if i['kind']==k])
            regs[k]=dict(peak=norm(d[:,ids]).max()*1000,rms=rms(d[:,ids])*1000,
                         tip_rms=rms(d[:,ids[u[ids]>.8]])*1000)
        magnitude=norm(d)*1000
        peak=magnitude.max(1)
        y=x+d
        stretch=np.stack([norm(i[a[valid]]-i[b[valid]])/length[valid]-1 for i in y])
        moving=np.flatnonzero(peak[102:]>=5)
        render=[json.loads(q.read_text()) for q in (root/key).glob('*.json')]
        assert len(render)==124
        hits={}
        for k in qc['static_rest']:
            samples=[row[key][k] for row in rows.values()]
            hits[k]={field:max(s[field] for s in samples) for field in samples[0]}
            hits[k]['max_net']=max(row[key][k]['total']-row['static'][k] for row in rows.values())
        result=dict(regions=regs,peak=peak.max(),peak_frame=peak.argmax(),end=peak[-1],
            root_max=magnitude[:,u<=.05].max(),mid_rms=rms(d[:,abs(u-.5)<.1])*1000,
            tip_rms=rms(d[:,u>.8])*1000,peak60=norm(d60).max()*1000,rate_rms=rms(d-d60)*1000,
            tip_dispersion=differences(tips),per_clump_nonrigid_mm=(np.array(err)*1000).tolist(),
            mean_nonrigid_mm=np.mean(err)*1000,relative_nonrigid=np.mean(err)/np.mean(
                [rms(d[:,v['ids']]) for v in g if v['kind'] in ('tail','secondary')]),
            peak_after_stop=peak[86:91].max(),step=norm(np.diff(d,axis=0)).max()*1000,
            second_difference=norm(np.diff(d,n=2,axis=0)).max()*1000,
            tail_x_peak_lag_frames=np.abs(tips[17:29,:,0]).mean(1).argmax(),
            recovery_frames=None if peak[-1]>=5 else int(moving[-1]+1) if len(moving) else 0,
            edge_extension_max=stretch.max(),edge_extension_p99=np.percentile(stretch,99),
            edge_compression_min=stretch.min(),surface_max=hits,reload=read(key+'-reload'),
            cycles={k:fn(i[k] for i in render) for k,fn in [('wall',sum),('cpu',sum),('rss_mib',max)]})
        if key!='A':
            result['solve']=read(key+'-solve')
            result['guides']={hz:guides(p,g,np.load(root/f'{key}{hz}.npz'),key,hz) for hz in (60,120)}
        qc[key]=result
        print(key,peak.max(),hits['eyes'],flush=True)
    (root/'QC.json').write_text(json.dumps(qc,indent=2,allow_nan=False,default=lambda i:i.item()))


if __name__=='__main__':
    measure(Path(sys.argv[1]))
