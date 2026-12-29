"""Whole-timeline study. Distances in torso coordinates, peak frame numbers start at one."""
from pathlib import Path
import numpy as np,json,sys
from fit_f import setup
from soft import volume,shell,response
from history import describe
from direction import project

d,w=map(Path,sys.argv[1:3])
g,q,m,roi,ind,ref,t,edges,skin,prox=setup(d,w)
force=np.load(w/'forces.npz')
outer=q['outer'];cam=np.load(d/'Release-native.npz')['cams']
cfg=json.loads((w/'calibration.json').read_text())
spans=json.loads((w/'maps.json').read_text())['B']
norm=lambda a:np.linalg.norm(a,axis=-1)
def normal(x):
    a,b,c=[x[:,i] for i in t.T]
    return np.cross(b-a,c-a)
def lengths(x):return norm(x[:,edges[:,1]]-x[:,edges[:,0]])
def peak(x):return int(np.argmax(x)+1)
def ranges(frames):
    return [[int(x[0]+1),int(x[-1]+1)] for x in np.split(frames,np.flatnonzero(np.diff(frames)>1)+1) if len(x)]
def lag(load,d):
    # Positive lag means displacement follows the load.
    correlations=[float(np.corrcoef(load[:len(d)-k],d[k:])[0,1]) for k in range(10)]
    i=int(np.argmax(correlations))
    return dict(frames=i,r=correlations[i])
def step(hz,damp):
    inp=np.zeros((120,2));inp[6:60]=.001
    a=response(inp,30,np.asarray(hz),np.asarray(damp))/.001
    return dict(overshoot_pct=((a[6:60].max(0)-1)*100).tolist(),
                settle_frames=[int(1+np.flatnonzero(abs(y)>.02)[-1]) for y in a[60:].T])
halves=[s*q['p'][:,0]>0 for s in [1,-1]]
shells=[shell(q['p'][s]) for s in halves]
def vol(x):return np.stack([volume(x[:,s],tri) for s,tri in zip(halves,shells)],1)
def compare(x,base):
    before=lengths(base)
    use=before.min(0)>.001
    strain=abs(lengths(x)[:,use]/before[:,use]-1)*100
    volume_pct=abs(vol(x[:,ind])/vol(base[:,ind])-1)*100
    inv=(normal(x)*normal(base)).sum(-1)<=0
    return dict(strain_pct=float(strain.max()),strain_p99=float(np.percentile(strain,99)),
                strain_frame=peak(strain.max(1)),volume_pct=float(volume_pct.max()),
                volume_frame=peak(volume_pct.max(1)),inversions=int(inv.sum()))
def local(x):return (x[:,roi]-m[:,None,:3,3])@m[:,:3,:3]

out={}
B=ref
F=local(np.load(w/'F.npy','r'))
root=np.load(w/'pose.npy','r')[:,298,:3,3]
hip=root[:,0]
extreme=np.argsort(norm(force['linear']))[-5:]
stop=np.argsort(-np.gradient(norm(np.gradient(root,axis=0))))[-5:]
kinds=np.load(d/'qc/projections.npz')['kind']
cuts=np.flatnonzero(kinds[1:]!=kinds[:-1])+1
special=[(200,209),(319,327),(452,464)]+[(a,j) for a,b,c,j in spans]
events={'hip_min':int(hip.argmin()),'hip_max':int(hip.argmax())}
for key,indices in [('acceleration',extreme),('deceleration',stop),('shot',cuts)]:
    for i in indices:events[key+str(i+1)]=int(i)
prior=None
for tag in 'FGHI':
    world=np.load(w/(tag+'.npy'),'r')
    assert all(np.isfinite(frame).all() for frame in world)
    x=local(world);y=x[:,ind];u=y[:,outer].mean(1)
    diff=y-F[:,ind]
    stats=describe(y,outer)
    stats['vs_B']=compare(x,B)
    stats['vs_F']=compare(x,F)
    dcenter=diff[:,outer].mean(1)
    dshape=norm(diff[:,outer]-dcenter[:,None])*1000
    stats['extra_shape_mm']=np.percentile(dshape,[50,95,100]).tolist()
    stats['vs_F_center_mm']=np.percentile(norm(dcenter)*1000,[50,95,100]).tolist()
    v=np.gradient(u,axis=0)*30
    a=np.gradient(v,axis=0)*30
    speed=norm(v);acc=norm(a)
    stats['speed_m_s']=[float(np.sqrt(np.mean(speed**2))),float(speed.max())]
    stats['acceleration_m_s2']=[float(np.sqrt(np.mean(acc**2))),float(acc.max())]
    stats['lag_xy']=[lag(force['linear'][:,i],u[:,i]) for i in (0,1)]
    if tag!='F':
        stats['unit_step']=step(cfg[tag]['hz'],cfg[tag]['damping'])
        side=[np.average(diff[:,s&outer],axis=1,weights=force['area'][s&outer]) for s in halves]
        twist=side[0][:,1]-side[1][:,1]
        torque=force['angular'][:,0,1]-force['angular'][:,1,1]
        stats['angular']=dict(differential_rms_mm=float(np.std(twist)*1000),
                             peak_mm=float(abs(twist).max()*1000),lag=lag(torque,twist))
    p=np.stack([project(row[q['ids']],c)[:,:2]*800 for row,c in zip(world,cam)])
    if tag=='F':baseline=p
    for name,r in [('F',baseline),('previous',prior if prior is not None else p)]:
        stats[name+'_px']=np.percentile(norm(p-r).max(1),[50,95,100]).tolist()
    prior=p
    info=np.load(w/('audit-'+tag+'.npz'))
    contacts=info['contacts'];arm=info['arm']
    hits=contacts[:,:,:,0].sum((1,2))
    body=contacts[:,1,[2,3,18],0].sum(1)
    stats['contacts']=dict(region=int(hits.sum()),skin_costume=int(body.sum()),arm=int(arm[:,0].sum()),
            arm_visible=int(sum(arm[:,3]>0)),arm_peak=peak(arm[:,3]),arm_cm2=float(arm[:,3].max()),
            max_proxy_mm=float(contacts[:,:,:,1].max()))
    if tag=='F':hits0=hits; arm0=arm
    new=np.flatnonzero(((arm[:,3]>0)&(arm0[:,3]==0))|(hits>hits0*1.05+5))
    stats['watch_new']=ranges(new)
    stats['watch']=dict()
    for i,j in special+stats['watch_new']:
        sl=slice(i-1,j)
        stats['watch'][f'{i}-{j}']=[float(norm(dcenter[sl]).max()*1000),int(body[sl].sum()),int(sum(arm[sl,3]>0)),float(acc[sl].max())]
    stats['events_mm']={f'{key}@{i+1}':(dcenter[i]*1000).tolist() for key,i in events.items()}
    stats['peak_acceleration_frame']=peak(acc)
    stats['max_shift_frame']=peak(norm(dcenter))
    stats['native']=json.loads((w/(tag+'-native.json')).read_text())
    stats['at_attachment_mm']=float(norm(diff[:,q['p'][:,1]>=-.087]).max()*1000)
    np.savetxt(w/('profile-'+tag+'.csv'),np.column_stack([np.arange(1,576),(u-u.mean(0))*1000,dcenter*1000,
        speed,acc,hits,body,arm[:,0],arm[:,3]]),fmt='%.6f',delimiter=',',comments='',
        header='frame,x_mm,y_mm,z_mm,dx_mm,dy_mm,dz_mm,speed_m_s,acc_m_s2,region_pairs,skin_costume_pairs,arm_pairs,visible_arm_cm2')
    print(tag,np.round(stats['center']['rms'],3),stats['vs_F'],stats['contacts'],flush=True)
    out[tag]=stats
    assert stats['vs_F']['inversions']==stats['vs_B']['inversions']==0
    assert stats['vs_F']['strain_pct']<17.1 and stats['vs_F']['volume_pct']<.5
(w/'qc.json').write_text(json.dumps(out,indent=2,allow_nan=False))
