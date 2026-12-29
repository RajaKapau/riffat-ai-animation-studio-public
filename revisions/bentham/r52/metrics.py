"""Evaluate motion against the same support intervals. Keep all geometry caches private."""
import csv,json,sys
from pathlib import Path
import numpy as np
from motion import Take,profile,unit,length,dot,log,T,runs

def stats(v):
    a=np.asarray(v)
    assert np.isfinite(a).all()
    return dict(zip(('min','median','p95','max','mean'),[round(float(x),7) for x in [*np.percentile(a,[0,50,95,100]),a.mean()]]))
def speeds(R):
    return np.r_[0,np.degrees(length(log(R[1:]@T(R[:-1]))))]
def angle(a,b):
    return np.degrees(np.arccos(np.clip(dot(unit(a),unit(b)),-1,1)))
def edge(v1,v2):
    return length(v1-v2)
def velocity(v):
    return np.diff(v,axis=0)
def xyz(x):
    return {k:stats(y) for k,y in zip('xyz',x.T)}
def yaw(x):
    return np.unwrap(np.arctan2(-x[:,1],-x[:,0]))*180/np.pi
def corr(x,y):
    return float(np.corrcoef(x.ravel(),y.ravel())[0,1])
def report(a,t,tag,file):
    r={}
    for key in ('base','tri','slots','uv','maps'):assert np.array_equal(a.geo[key],t.geo[key]),key
    for key in ('names','rest','cam'):assert np.array_equal(a.rig[key],t.rig[key]),key
    hashed=t.rig['hashes']==a.rig['hashes']
    assert hashed[:,:5].all()
    r['matches']=dict(zip(['camera','expression_keys','stage_matrices','unmapped_local_bones','object_root','all_bone_matrices'],map(int,hashed.sum(0))))
    p=t.p
    n=t.n
    fps=t.fps
    steady=(a.steady>.92)
    r['frames']=n
    r['steady_frames']=int(steady.sum())
    r['protected_turns']=[[int(l+1),int(h)] for l,h in runs(a.turn_mask)]
    def maxd(key):
        return float(length(t.p[key]-a.p[key]).max()*1000)
    r['root_mm']=maxd('root')
    r['root_first_to_last_mm']=float(length(t.p['root'][-1]-t.p['root'][0])*1000)
    r['max_hip_distance_mm']=float((length(t.hip-a.hip)*1000).max())
    r['hip_delta_mm']=xyz((t.hip-a.hip)*1000)
    r['hip_extent_mm']=(np.ptp(t.hip,axis=0)*1000).tolist()
    r['wrist_peak_mm']=max(maxd('wristL'),maxd('wristR'))
    r['head_peak_mm']=maxd('head')
    r['head_world_orientation_deg']=stats(np.degrees(length(log(t.R['head']@T(a.R['head'])))))
    r['hip_vel_corr']=corr(velocity(a.hip),velocity(t.hip))
    r['wrist_vel_corr']=min(corr(velocity(a.p['wrist'+s]),velocity(p['wrist'+s])) for s in 'LR')
    r['hip_x_corr']=corr(a.hip[:,0],t.hip[:,0])
    r['hip_compression_mm']=stats(1000*(a.hip[:,2]-t.hip[:,2]))
    r['turn_max_delta_mm']=max(float(length(p[k][a.turn_mask]-a.p[k][a.turn_mask]).max()*1000) for k in p)
    r['load_proxy_mean_L']=float(t.load.mean())
    r['com_minus_support_xy_mm']=stats(1000*length((t.com-t.cop)[steady,:2]))
    r['com_minus_original_support_xy_mm']=stats(1000*length((t.com-a.cop)[steady,:2]))
    r['foot']={}
    rows={'frame':np.arange(1,n+1),'version':[tag]*n,'turn':a.turn_mask.astype(int),
          'left_load':t.load,'lateral':t.hip[:,0],'depth':t.hip[:,1],'height':t.hip[:,2],
          'com_x':t.com[:,0],'com_y':t.com[:,1],'com_z':t.com[:,2]}
    rot=t.R['pelvis']@t.rest['pelvis'][:3,:3].T
    rows['yaw_deg']=yaw(t.lateral)
    rows['roll_deg']=np.degrees(np.arcsin(np.clip(rot[:,2,0],-1,1)))
    rows['pitch_deg']=np.degrees(np.arctan2(-rot[:,2,1],rot[:,2,2]))
    rows['shoulder_yaw_deg']=yaw(p['armL']-p['armR'])
    rows['counter_deg']=(rows['shoulder_yaw_deg']-rows['yaw_deg']+180)%360-180
    r['hip_angles']={k:stats(rows[k]) for k in ['roll_deg','pitch_deg','counter_deg']}
    r['yaw_step_deg']=stats(abs(velocity(rows['yaw_deg'])))
    r['pelvis_rotation_change_deg']=stats(np.degrees(length(log(t.R['pelvis']@T(a.R['pelvis'])))))
    r['spine_vs_chest_step_deg']=stats(speeds(T(t.R['spine'])@t.R['chest'])[steady])
    r['tracking']={}
    for k in ['root','pelvis','spine','thorax','chest','neck','head','armL','armR','wristL','wristR','hipL','hipR','kneeL','kneeR','ankleL','ankleR']:
        omega=speeds(t.R[k])
        vel=np.diff(p[k],axis=0)
        acc=np.diff(vel,axis=0)
        r['tracking'][k]={'peak_speed_per_s':float(length(vel).max()*fps),'peak_accel_per_s2':float(length(acc).max()*fps*fps),
             'p95_steady_accel_per_s2':float(np.percentile(length(acc)[steady[1:-1]],95)*fps*fps),
             'peak_deg_frame':float(omega.max()),'peak_frame':int(omega.argmax())+1,
             'over90':int(sum(omega>90)),'new_over90':int(sum((omega>90)&(speeds(a.R[k])<=90)))}
    rows['hip_step_mm']=np.r_[0,1000*length(velocity(t.hip))]
    r['hip_step_mm']=stats(rows['hip_step_mm'][steady])
    r['hip_accel_per_s2']=stats(fps*fps*length(velocity(velocity(t.hip)))[steady[1:-1]])
    r['segment_peak_length_change_mm']=0.
    for side in 'LR':
        for lo,hi in [('hip','knee'),('knee','ankle'),('arm','elbow'),('elbow','wrist')]:
            def measured(take):return length(take.p[lo+side]-take.p[hi+side])
            r['segment_peak_length_change_mm']=max(r['segment_peak_length_change_mm'],float(abs(measured(a)-measured(t)).max()*1000))
        h,k,x=[p[key+side] for key in ['hip','knee','ankle']]
        flex=angle(k-h,x-k)
        foot=t.foot[side]
        q=a.foot[side]['plant']
        mask=q[:-1]&q[1:]
        slip=1000*length(velocity(foot['point'][:,:2]))
        rows['support_'+side]=q.astype(int)
        rows['gap_mm_'+side]=foot['gap']*1000
        rows['speed_mm_'+side]=np.r_[0,slip]
        rows['flex_deg_'+side]=flex
        gap=foot['gap']*1000
        r['foot'][side]=dict(segments=a.foot[side]['segments'],stance_pairs=int(mask.sum()),
            slip_mm_frame=stats(slip[mask]),sliding_path_mm=float(slip[mask].sum()),
            ankle_mm_frame=stats(1000*length(velocity(x[:,:2]))[mask]),
            heel_mm_frame=stats(1000*length(velocity(foot['heel'][:,:2]))[mask]),
            toe_mm_frame=stats(1000*length(velocity(foot['ball'][:,:2]))[mask]),
            sole_gap_mm=stats(gap),stance_gap_mm=stats(gap[q]),above_30mm=int((gap>30).sum()),
            knee_flex=stats(flex),knee_second_diff=stats(abs(np.diff(flex,n=2))),
            wide_gap_mm=stats(gap[85:188]),above_140=int((flex>140).sum()))
    geom=t.geo
    idx=np.flatnonzero(geom['slots']==t.cfg['face_slot'])
    face=np.unique(geom['tri'][idx])
    z=t.mesh[:,:,2].min(axis=1)
    r['ground_min']=float(z.min())
    r['ground_max']=float(z.max())
    r['penetrating_frames']=int(sum(z<0))
    r['finite']=bool(np.isfinite(t.mesh.min()))
    r['face_abs_ndc']=[0.,0.]
    for i in range(n):
        v=t.mesh[i,face];m=t.rig['cam'][i]
        xy=v@m[:2,:3].T+m[:2,3]
        w=v@m[3,:3]+m[3,3]
        assert w.min()>0
        r['face_abs_ndc']=np.maximum(r['face_abs_ndc'],abs(xy/w[:,None]).max(0)).tolist()
    if file:
        writer=csv.writer(file,lineterminator='\n')
        if tag=='A':writer.writerow(list(rows))
        for row in zip(*rows.values(),strict=True):writer.writerow([round(float(i),6) if isinstance(i,(float,np.floating)) else i for i in row])
    return r

if __name__=='__main__':
    root,out,*labels=sys.argv[1:]
    out=Path(out)
    out.mkdir(exist_ok=True,parents=True)
    config,profile_motion=profile('bentham'),profile('bars')
    a=Take(Path(root)/'A',config,profile_motion)
    summary={}
    with (out/'sequence.csv').open('w') as f:
        for folder in labels:
            key=folder.split('=')[0]
            sub=folder.split('=')[-1]
            t=a if sub=='A' else Take(Path(root)/sub,config,profile_motion)
            r=report(a,t,key,f if key in 'ABCD' else None)
            summary[key]=r
            print(key,'peak drift',r['max_hip_distance_mm'],'knee',r['foot']['L']['knee_flex'],'ground',r['ground_min'],'face',r['face_abs_ndc'],flush=True)
    (out/'metrics.json').write_text(json.dumps(summary,indent=2,allow_nan=False)+'\n')
