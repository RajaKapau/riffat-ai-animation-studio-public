"""Audit the evaluated surface in each attachment's moving frame. Distances in mm."""
from motion import *
from hair import local_motion
from strain import edges
from scipy.signal import find_peaks
import csv

def response(u,h,mask):
    # Peak lag on displacement versus opposite acceleration of a virtual fixed tip.
    point=u.mean((0,1))*.001
    driver=h[:,:3,3]+h[:,:3,:3]@point
    a=-np.diff(blur(driver,1.6,axis=0),2,axis=0,prepend=driver[:1],append=driver[-1:])
    force=np.einsum('ti,tji->tj',a,np.linalg.inv(h[:,:3,:3]))
    m=u.mean(1)
    d=m-m[mask].mean(0)
    windows=[]
    for lag in range(13):
        ix=np.flatnonzero(mask & np.roll(mask,-lag))
        ix=ix[(ix>=2)&(ix<len(mask)-lag-2)]
        v=force[ix];f=d[ix+lag]
        windows.append(np.sum(v*f)/max(np.linalg.norm(v)*np.linalg.norm(f),1e-9))
    peaks=norm(d)
    top=find_peaks(peaks,distance=9,height=np.percentile(peaks[mask],70))[0]
    decay=[]
    for i in top:
        if not mask[i]:continue
        for j in range(i+1,min(i+31,len(d))):
            if not mask[j]:break
            if peaks[j]<=peaks[i]*.5:
                decay.append(j-i);break
    return dict(lag=int(np.argmax(windows)),corr=max(windows),half_frames=np.median(decay) if decay else None,
                recovered=len(decay),peak_count=int(mask[top].sum()))
def audit(w,tag):
    g,p=inputs(w);cfg=read_cfg()
    q=dict(np.load(w/'plans'/('D.npz' if tag=='A' else tag+'.npz')))
    X=np.load(w/tag/'mesh.npy','r');base=np.load(w/'A/mesh.npy','r')
    mask=stable(len(X),cfg['stable'])
    data={};series={};rows=[]
    t=g['tri']
    for slot in range(len(json.loads((w/'reference.json').read_text())['materials'])):
        vert=np.unique(t[g['slots']==slot])
        v,b,z=g['weights'].T
        joints=np.unique(b[np.isin(v,vert)&(z>0)])
        rows.append([slot,len(vert),int((g['slots']==slot).sum()),len(joints),len(np.intersect1d(joints,q['ids']))])
    with open(w/'qc'/f'{tag}-materials.csv','w') as fp:
        tab=csv.writer(fp);tab.writerow(['slot','vertices','triangles','bones','targeted']);tab.writerows(rows)
    with open(w/'qc'/f'{tag}-joints.csv','w') as fp:
        tab=csv.writer(fp);tab.writerow(['family','bone','parent','carrier','stage','length_mm','vertices','sum_weight','constraints','p95_deg_from_f1','p95_deg_s','added_max_deg'])
        for j,joint in enumerate(q['ids']):
            r=p['rot'][:,joint] if tag=='A' else q['rot'][:,j]
            a=Rotation.from_quat(r)
            weights=z[(b==joint)&(z>0)]
            tab.writerow([q['groups'][j],g['names'][joint],g['names'][g['parent'][joint]],g['names'][q['carriers'][j]],q['level'][j],round(1000*g['length'][joint],3),len(weights),round(weights.sum(),3),g['constraints'][joint],
               round(np.degrees(np.percentile((a*a[0].inv()).magnitude(),95)),3),round(30*np.degrees(np.percentile((a[1:]*a[:-1].inv()).magnitude(),95)),3),0 if tag=='A' else round(np.degrees(norm(q['delta'][:,j]).max()),3)])
    for group in cfg['families']:
        ids=q['groups']==group
        for root in (np.unique(q['roots'][ids]) if group=='tails' else [None]):
            match=ids if root is None else ids&(q['roots']==root)
            label=group if root is None else group+str(root)
            chunks=[];verts=[];layers=[];timing=[]
            for j in np.unique(q['carriers'][match]):
                pick=match&(q['carriers']==j)
                h=local_transform(g,p,g['names'][j])
                idx=np.flatnonzero(influence(g,q['ids'][pick])>.5)
                if not len(idx):continue
                u=local_motion(g,h,X,idx)+g['base'][idx]*1000
                dep=np.stack([influence(g,q['ids'][pick&(q['level']==k)])[idx] for k in range(q['level'][pick].max()+1)]).argmax(0)
                timing.append(response(u[:,dep==dep.max()],h,mask))
                chunks.append(u);verts.append(idx);layers.append(dep)
            if not chunks:raise ValueError(label)
            u=np.concatenate(chunks,axis=1);idx=np.concatenate(verts);dep=np.concatenate(layers)
            amp=norm(u-u[mask].mean(0))
            edge=np.unique(edges(t[np.isin(t,idx).sum(1)>=2]),axis=0)
            i,j=edge.T
            rest=norm(g['base'][i]-g['base'][j])
            keep=rest>.0005
            i=i[keep];j=j[keep]
            lengths=norm(X[:,i]-X[:,j])
            ref=norm(base[:,i]-base[:,j])
            strain=np.abs(lengths/rest[keep]-1)*100
            extra=np.abs(lengths-ref)/rest[keep]*100
            d=norm(X[:,idx]-base[:,idx])*1000
            stat=dict(vertices=len(idx),local_median=np.median(amp),stable_median=np.median(amp[mask]),local_p95=np.percentile(amp,95),max=np.max(amp),
                 cover5=100*np.mean(np.mean(amp[mask],axis=0)>=5),cover20=100*np.mean(np.mean(amp[mask],axis=0)>=20),
                 median_by_level=[np.median(amp[mask][:,dep==k]) if (dep==k).any() else None for k in range(dep.max()+1)],
                 delta_tip=np.median(d[mask][:,dep==dep.max()]),jerk_p95=np.percentile(norm(np.diff(u,n=3,axis=0)),95),
                 strain_p99_max=[np.percentile(strain,99),strain.max()],extra_p99_max=[np.percentile(extra,99),extra.max()],worst=int(np.argmax(extra.max(1))+1),timing=timing)
            data[label]=stat
            for n,seq in dict(local_mm=np.median(amp,1),tip_mm=np.median(amp[:,dep==dep.max()],1),extra_pct=extra.max(1),strain_pct=strain.max(1)).items():
                series[label+'_'+n]=seq
    print(tag,[(k,v['vertices'],round(float(v['stable_median']),2)) for k,v in data.items()],flush=True)
    (w/'qc'/(tag+'-audit.json')).write_text(json.dumps(data,indent=2,default=float,allow_nan=False))
    np.savetxt(w/'qc'/(tag+'-frames.csv'),np.array([np.arange(1,len(X)+1),*series.values()]).T,delimiter=',',fmt='%.5f',header='frame,'+','.join(series),comments='')
if __name__=='__main__':
    for tag in sys.argv[2]:audit(Path(sys.argv[1]),tag)
