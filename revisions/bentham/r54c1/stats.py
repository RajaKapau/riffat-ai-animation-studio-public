"""Describe the complete time series without inferring artistic approval."""
import json,sys,numpy as np
from pathlib import Path
def stats(a):
    return np.round(np.percentile(a,[0,50,95,100]),5).tolist()
def periods(a):
    u=np.diff(np.r_[0,a,0])
    return [[int(x+1),int(y)]for x,y in zip(np.flatnonzero(u>0),np.flatnonzero(u<0))]
def measure(w):
    poses=dict(np.load(w/'pose.npz'));out={}
    for key in ['old','A','B','C','D','native']:
        spec=dict(np.load(w/(('D'if key in ['native','old']else key)+'.npz')))
        shots=spec['shot']
        file=w/('native.npz' if key=='native' else 'eval-'+key+'.npz')
        if not file.exists():continue
        data=dict(np.load(file));info=out[key]={}
        openeye=(np.max(poses['expr'][:,6:10],axis=1)<.55)
        for family,mask in [('CU',shots%2==0),('NC',shots%2==1)]:
            bd=data['bounds'][mask];occ=data['occlusion'][mask]
            head=bd[:,0];body=bd[:,1,:3]
            o=occ[:,:2];hands=np.isin(occ,[2,3,4]).any(2)
            hair=occ==1
            tracked=mask&openeye
            projected=np.linalg.norm(data['marks'][mask,0,:2]-data['marks'][mask,1,:2],axis=1)
            e=dict(frames=int(mask.sum()),sampled_open=int(tracked.sum()),angle=stats(data['angles'][tracked,1:]),
                head=stats(data['angles'][mask,0]),hair_edge=stats(head.min(1)),upper_edge=stats(body.min(1)),
                head_out=int(sum(head.min(1)<0)),upper_out=int(sum(body.min(1)<0)),
                hand_out=int(sum(bd[:,2].min(1)<0)),arm_out=int(sum(bd[:,3].min(1)<0)),
                limb_occlusion=int(hands.any(1).sum()),hand_counts=hands.sum(0).tolist(),
                hair_counts=hair.any(2).sum(0).tolist(),occlusion_by_landmark=(occ>0).any(2).sum(0).tolist(),
                eye_both_open_clear=int((~data['occlusion'][tracked,:2].any((1,2))).sum()),
                eye_width_normalized=stats(projected),
                face_by_arms=periods(mask & np.isin(data['occlusion'],[2,3,4]).any((1,2))))
            if 'correction' in data:e['correction_deg']=[stats(a)for a in data['correction'][mask].T]
            if 'lever' in data:e['head_only_eye_axis']=stats(data['lever'][tracked])
            if key!='old':
                cam=data.get('cameras',spec['camera'])
                dx=[];ds=[];acc=[];angles=[]
                for k in np.unique(shots[mask]):
                    take=shots==k;z=cam[take]
                    dx.extend(np.linalg.norm(np.diff(z[:,13:],axis=0),axis=1))
                    ds.extend(np.abs(np.diff(z[:,12]))*36)
                    acc.extend(np.linalg.norm(np.diff(z[:,13:],axis=0,n=2),axis=1))
                    if family=='NC':
                        world=poses['root'][take,None]@poses['pose'][take][:,[162,225]]
                        d=world[:,1,:3,3]-world[:,0,:3,3]
                        base=np.median(np.unwrap(np.arctan2(-d[:,1],d[:,0])))
                        angles.append([int(k),float(np.degrees(base)),*stats(np.degrees(np.arctan2(z[:,9],z[:,10])-base)),*stats(-np.degrees(np.arcsin(z[:,11])))])
                e.update(angles_verified=angles,lens=stats(cam[mask,12]*36),lens_step=stats(ds),shift_step=stats(dx),shift_acceleration=stats(acc))
            info[family]=e
        if key=='native':
            info['errors']=data['errors'].max(0).tolist()
            info['unique']=len(set(data['meshhash']))
    (w/'summary.json').write_text(json.dumps(out,indent=2))
    for k,z in out.items():
        for f in ['CU','NC']:
            a=z[f];print(k,f,a['angle'],a['head_out'],a['upper_out'],a['hand_out'],a['limb_occlusion'],a['hair_counts'],a['eye_both_open_clear'])
if __name__=='__main__':measure(Path(sys.argv[1]))
