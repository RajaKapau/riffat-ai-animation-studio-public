"""Coverage measured on evaluated vertices, not on counts of keyframes."""
from pathlib import Path
import numpy as np,json,sys,csv,time
from hair import *
from guides import sectors
from protect import envelope
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

def rnd(x):return round(float(x),4)
def norm(x):return np.linalg.norm(x,axis=-1)
def ranges(x):return list(map(rnd,np.percentile(x,[10,25,50,75,90,95,100])))
def percentage(x):return rnd(100*np.mean(x))
def masks(x,c):
    X,Y,Z=x.T
    phi,front,t,free=sectors(x,c)
    root=free<1.e-5
    bang=(front>.38)&(Y<-59)
    lower=(Z<1532)
    side=(abs(X)>60)&(Y<54)
    sectors_by_class={'anchor':root,'central':bang&(abs(X)<26),'bangL':bang&(X>=26),
        'bangR':bang&(X<=-26),'front':(Y<-40)&(Z<1595),'lower':lower,
        'sideL':side&(X>0),'sideR':side&(X<=0),'rear':Y>18,'top':np.ones(len(x),bool)}
    result={};taken=np.zeros(len(x),bool)
    for name,mask in sectors_by_class.items():
        result[name]=mask&~taken
        taken|=mask
    result.update(tips=(t>.85)&~root,mid=(t>.28)&(t<=.65)&~root,proximal=(t<=.28)&~root,
                  mobile=~root,all=taken)
    return result

def summarize(w,tag):
    cfg=profile(Path(__file__).parent/'profiles/bentham.json')
    g=dict(np.load(w/'geometry.npz'));carrier=cfg['head']
    h=vertices(g,cfg['slots']);x=g['base'][h]*1000
    p=dict(np.load(w/tag/'poses.npz'))
    H=np.load(w/'H.npy')
    X=np.load(w/tag/'mesh.npy','r')
    t,e,island=graph(g,h)
    masks_by_area=masks(x,cfg)
    shell,_=envelope(x,len(X),cfg['shell'],(t,e,island))
    masks_by_area['outer_mobile']=masks_by_area['mobile']&(shell>.5)
    masks_by_area['inner_support']=masks_by_area['mobile']&(shell==0)
    sample=stable(len(X),cfg['stable'])
    u=local_motion(g,H,X,h)
    assert np.isfinite(u).all()
    desired=np.load(w/(tag+'-local.npy'),'r')
    if tag in 'BCDE':
        band,fade=envelope(x,len(u),cfg['shell'],(t,e,island))
        a=np.load(w/'A-local.npy','r')
        desired=a+(desired-a)*band[None,:,None]*fade[:,None,None]
    err=norm(u-desired)
    offset=u-u[sample].mean(0)
    distance=norm(offset)
    avg=distance[sample].mean(0)
    drift=norm(np.diff(offset,n=3,axis=0))
    v,b,wt=g['weights'].T
    j=g['names'].tolist().index(carrier)
    weight=np.bincount(v.astype(int),weights=(b==j)*wt,minlength=len(g['base']))[h]
    rigid=weight>.99999
    mobile=masks_by_area['mobile']
    rigid_islands=[int(i)for i in np.unique(island) if rigid[island==i].all()]
    r=dict(tag=tag,count=len(h),islands=len(np.unique(island)),rigid_islands=len(rigid_islands),
        weight_head_only=int(rigid.sum()),head_only_mobile=int((rigid&mobile).sum()),
        rms_compression_mm=rnd(np.sqrt((err**2).mean())),max_compression_mm=rnd(err.max()),groups={})
    for name,m in masks_by_area.items():
        measured=avg[m]
        r['groups'][name]=dict(n=int(m.sum()),mean_mm=rnd(measured.mean()),distribution=ranges(measured),
            bands_pct=[percentage(measured<1),percentage((measured>=1)&(measured<5)),percentage(measured>=5)],
            at10_pct=percentage(measured>=10),head_weight=rnd(weight[m].mean()),
            all_frames_mean_mm=rnd(distance[:,m].mean()),peak_mm=rnd(distance[:,m].max()))
    # Absolute displacement in a fixed frame independent of head/camera motion.
    def hull(y):return ConvexHull(y[:,[0,2]]).volume
    ref=x+u[sample].mean(0)
    area=hull(ref)
    delta=np.array([hull(x+q)for q in u])/area-1.
    r['hull_change_pct']=ranges(100*abs(delta[sample]))
    r['jerk_mm_frame3']=ranges(drift[:,mobile])
    r['matched95to127_mm']=ranges(norm(u[126,mobile]-u[94,mobile]))
    a,b=e.T
    length=norm(x[a]-x[b]); keep=length>=.5
    a,b,length=a[keep],b[keep],length[keep]
    stretches=[];peak=[]
    for start in range(0,len(u),24):
        y=u[start:start+24]+x
        d=y[:,a]-y[:,b]
        d=np.sqrt(np.einsum('...i,...i->...',d,d))-length
        peak.extend(abs(d).max(1));stretches.extend(abs(d/length))
    z=100*np.stack(stretches)
    ff,ee=np.unravel_index(z.argmax(),z.shape)
    r['edges']=dict(n=len(length),p95_p99_p999_max_pct=list(map(rnd,np.percentile(z,[95,99,99.9,100]))),
        frame=int(ff+1),pair=[int(h[a[ee]]),int(h[b[ee]])],rest_mm=rnd(length[ee]),max_change_mm=rnd(max(peak)))
    # Measure local motion of the actual FK and the projected surface independently.
    ids=np.array([k for k,name in enumerate(g['names']) if 'hair' in name and (k in np.unique(g['weights'][:,1]))])
    m=p['mats'][:,ids,:3,:3].astype(float)
    rel=np.linalg.inv(p['mats'][:,g['parent'][ids],:3,:3].astype(float))@m
    rot=Rotation.from_matrix(rel.reshape(-1,3,3))
    speed=(rot[len(ids):]*rot[:-len(ids)].inv()).magnitude().reshape(len(X)-1,-1)*180/np.pi*cfg['fps']
    r['fk_deg_s']=ranges(speed)
    r['bones']=len(ids)
    # Surface lift and tip delay in the same non-turn spans.
    first=offset[:,masks_by_area['mid']].mean(1)
    last=offset[:,masks_by_area['tips']].mean(1)
    r['tip_minus_mid_mm']=ranges(norm(last-first)[sample])
    scores=[]
    for l in range(-7,8):
        idx=np.arange(8,len(X)-8);idx=idx[sample[idx]&sample[idx+l]]
        a=np.diff(first,axis=0)[idx].ravel();b=np.diff(last,axis=0)[idx+l].ravel()
        scores.append(rnd((a@b)/(norm(a)*norm(b))))
    r['tip_lag_frames']=int(np.argmax(scores))-7;r['lag_scores']=scores
    q=w/'qc'
    local=dict(avg=avg,rigid=rigid,ids=h,shell=shell,anchor=~mobile,mean=ref,underused=mobile&(avg<1))
    if tag in 'BCDE':
        for key in ('correction','temple','surface'):
            m=np.load(w/tag/(key+'.npy'),'r')
            local[key]=m.max(0)
            r[key+'_peak_mm']=rnd(m.max())
    np.savez_compressed(q/(tag+'-field.npz'),**local)
    with (q/(tag+'-frames.csv')).open('w',newline='')as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow(['frame','stable','mobile_mean_mm','mobile_pct_ge5','tip_mean_mm','hull_change_pct','max_strain_pct','max_edge_change_mm','surface_jerk_p95','peak_FK_deg_s'])
        mean=distance[:,mobile].mean(1)
        prop=(distance[:,mobile]>=5).mean(1)*100
        tip=distance[:,masks_by_area['tips']].mean(1)
        jerk=np.percentile(drift[:,mobile],95,axis=1)
        for i in range(len(X)):
            writer.writerow([i+1,int(sample[i]),rnd(mean[i]),rnd(prop[i]),rnd(tip[i]),rnd(100*delta[i]),rnd(z[i].max()),rnd(peak[i]),rnd(jerk[i-3]) if i>=3 else '',rnd(speed[i-1].max()) if i else ''])
    (q/(tag+'.json')).write_text(json.dumps(r,indent=2)+'\n')
    print(tag,r['groups']['mobile']['bands_pct'],r['groups']['mobile']['mean_mm'],r['edges']['p95_p99_p999_max_pct'],flush=True)
if __name__=='__main__':
    for tag in sys.argv[2]:summarize(Path(sys.argv[1]),tag)
