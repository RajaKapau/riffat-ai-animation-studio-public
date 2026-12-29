"""Source-frame and output-frame QC. The clock starts at F1, t=0."""
from pathlib import Path
import numpy as np,json,sys,csv
from timing import landmarks
from retime import mapping

d,w=map(Path,sys.argv[1:3])
read=lambda name:json.loads((w/name).read_text())
maps=read('maps.json');q=read('beats.json')
step=q['period']*30
grid=np.array([g[1]*30+1 for g in q['beats']])
err=lambda f:float(f-grid[np.argmin(abs(f-grid))])
g=dict(np.load(d/'geometry.npz'))
v,b,weights=g['weights'].T
feet=[v[(b==j)&(weights>.4)].astype(int) for j in [301,351]]
regions=[np.unique(g['tri'][np.isin(g['slots'],slots)]) for slots in [[11,12],[8]]]
timeline=np.arange(1,576)
control=np.load(d/'Release.npy','r')
allstats={};rows=[]
risk=[(200,209),(319,327),(452,464)]
baseaudit=np.load(d/'qc/pairs-Release.npz')['data']


def dynamics(x):
    l,r=landmarks(g,x,['左腕','右腕'])
    angle=np.degrees(np.unwrap(np.arctan2(*(r-l)[:,[1,0]].T)))
    speed=np.r_[0,np.diff(angle)]
    root=(l+r)*.5
    values={'yaw':angle,'angle_step':abs(speed),'angular_accel':abs(np.gradient(speed)),
            'speed_m_s':np.r_[0,np.linalg.norm(np.diff(root,axis=0),axis=1)*30]}
    for key,ids in zip(('hair','fabric'),regions):
        z=x[:,ids]-root[:,None,:]
        values[key+'_m_s']=np.r_[0,np.linalg.norm(np.diff(z,axis=0),axis=2).max(1)*30]
        values[key+'_accel']=np.r_[0,np.linalg.norm(np.diff(z,2,axis=0),axis=2).max(1)*900,0]
    for key,ids in zip(('left','right'),feet):
        z=x[:,ids]
        low=z[:,:,2].min(1)
        values[key+'_floor_mm']=low*1000
        # Same sole vertices near ground in adjacent frames, allowing pivoting.
        use=(z[:,:,2]<.009)
        delta=np.linalg.norm(np.diff(z[:,:,:2],axis=0),axis=2)
        values[key+'_slip_mm']=np.r_[0,np.ma.median(np.ma.array(delta,mask=~(use[1:]&use[:-1])),axis=1).filled(0)*1000]
    return values


def window(i,j):
    u=slice(i-1,j)
    summary={k:float(x[u].min() if 'floor' in k else x[u].max()) for k,x in stats.items() if k!='yaw'}
    summary.update(pairs=int(arm[u,0].sum()),frames=int(sum(arm[u,0]>0)),
                   visible=int(sum(arm[u,3]>0)),peak_mm=float(arm[u,1].max()),
                   max_area_cm2=float(arm[u,3].max()),triangles=int(contacts[u,:,:,0].sum()))
    return summary


for tag in 'DABCEF':
    x=control if tag=='D' else np.load(w/(tag+'.npy'),'r')
    assert len(x)==575 and all(np.isfinite(frame).all() for frame in x)
    z=np.load(w/('audit-'+tag+'.npz'))
    arm=z['arm']; contacts=z['contacts'] if tag in 'ABC' else baseaudit
    assert len(arm)==len(contacts)==575
    stats=dynamics(x) if tag in 'DABC' else {}
    meta=window(1,575)
    if tag in 'DEF':
        meta['region_pairs']=int(z['contacts'][:,:,:,0].sum())
        del meta['triangles']
    meta['watch']={str(a):window(a,b) for a,b in risk}
    if tag in 'DABC':
        spans=maps.get(tag,[[a,b,b,j] for a,b,_,j in maps['A']])
        for n,(a,b,e,j) in enumerate(spans):
            next_start=spans[n+1][0] if n<3 else 575
            end=int(np.ceil(e))
            u=window(a,end)
            meta['turn'+str(n+1)]=u
            meta['rejoin'+str(n+1)]=window(a,j)
            delta=stats['yaw'][end-1]-stats['yaw'][a-1]
            assert np.sign(delta)==(1 if n==0 else -1)
            moved=[int(round(g)) for g in grid if b<round(g)<j and e!=b]
            row=dict(rotation=n+1,variant=tag,start_D2=a,start=a,end_D2=b,end=e,
                     frames_D2=b-a,frames=e-a,seconds=(e-a)/30,beats_D2=(b-a)/step,beats=(e-a)/step,
                     gap_D2=next_start-b,gap=next_start-e,gap_change=b-e,
                     start_grid_error=err(a),old_end_grid_error=err(b),end_grid_error=err(e),
                     rejoin=j,affected_post_beats=' '.join(map(str,moved)),turn_yaw_deg=delta,
                     peak_deg_frame=u['angle_step'],peak_hair_m_s=u['hair_m_s'],peak_fabric_m_s=u['fabric_m_s'],
                     arm_pairs=u['pairs'],visible_proxy_frames=u['visible'],peak_mm=u['peak_mm'],
                     foot_slip_mm=max(u['left_slip_mm'],u['right_slip_mm']))
            rows.append({k:round(v,4) if isinstance(v,float) else v for k,v in row.items()})
        m=mapping(timeline,spans)
        meta['anchors']={int(round(g)):round(float(mapping([g],spans)[0]-g),3) for g in grid if abs(mapping([g],spans)[0]-g)>.001}
        meta['feet_near_floor']=[int(sum(stats[k+'_floor_mm']<=9)) for k in ('left','right')]
        assert np.all(np.diff(m)>0) and np.max(stats['angle_step'])<180
        np.savetxt(w/('timeline-'+tag+'.csv'),np.column_stack([timeline,m,*stats.values(),arm]),delimiter=',',fmt='%.6f',comments='',
                  header='output,source,'+','.join(stats)+',pairs,proxy_mm,area_cm2,visible_cm2')
    allstats[tag]=meta
    print(tag,{k:round(v,3) for k,v in meta.items() if isinstance(v,(float,int))},flush=True)
for tag in 'EF':
    for a in allstats[tag]['watch'].values():del a['triangles']
(w/'motion.json').write_text(json.dumps(allstats,indent=2))
with (w/'rotations.csv').open('w') as f:
    tab=csv.DictWriter(f,fieldnames=list(rows[0]));tab.writeheader()
    tab.writerows(sorted(rows,key=lambda r:(r['rotation'],'DABC'.index(r['variant']))))
