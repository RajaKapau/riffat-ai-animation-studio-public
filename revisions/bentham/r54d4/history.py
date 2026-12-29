"""Measure movement in torso coordinates. Never infer shape change from travel."""
from pathlib import Path
import json,sys
import numpy as np
from fit_f import setup
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r53'))
from physics import level


def summarize(x):
    y=(x-x.mean(0))*1000
    y=np.c_[y,np.linalg.norm(y,axis=1)]
    return dict(rms=np.sqrt((y*y).mean(0)).tolist(),peak=abs(y).max(0).tolist())


def describe(x,outer):
    y=x[:,outer]
    center=y.mean(1)
    delta=y-y.mean(0)
    residual=delta-delta.mean(1,keepdims=True)
    return dict(center=summarize(center),residual_mm=np.percentile(np.linalg.norm(residual,axis=2)*1000,[50,95,100]).tolist())


if __name__=='__main__':
    d,w=map(Path,sys.argv[1:3])
    g,q,m,roi,ind,ref,t,edges,skin,prox=setup(d,w)
    ids=q['ids'];outer=q['outer'];old=w.parents[1]/'D3'
    M=np.load(w/'pose.npy','r')
    def local(x,c):
        return (x-c[:,None,:3,3])@c[:,:3,:3]
    r=np.load(d/'A-native.npz')['pose'][:,6]@np.linalg.inv(g['rest'][6])
    stats={}
    for name,file,c in [('D2',d/'Release.npy',r),('D3F',old/'F.npy',r),('D3B',old/'B.npy',m),('D4F',w/'F.npy',m)]:
        x=local(np.load(file,'r')[:,ids],c)
        stats[name]=describe(x,outer)
        if name=='D2':z=x
        if name=='D3F':stats['old_F_delta']=summarize((x-z)[:,outer].mean(1))
    stats['new_F_delta']=summarize((x-ref[:,ind])[:,outer].mean(1))
    stats['joint_centers']=summarize(local(M[:,286:296,:3,3],m).mean(1))
    stats['bone_tips']=summarize(local(M[:,[288,293]][:,:,:3,3],m).mean(1))
    z=np.load(w/'channels.npz')
    for key in ['ref','active']:
        co=level(z[key],4,[1.95,2,2.52])
        channel=(co@z['vectors'].reshape(3,-1)).reshape(x.shape)
        stats[key+'_Bodice']=summarize(channel[:,outer].mean(1))
    stats['channels_note']='ref and active are pre-skin mean key contributions on the recovered mesh, original timing'
    for k,v in stats.items():
        if isinstance(v,dict):print(k,np.round(v.get('center',v)['rms'],4),np.round(v.get('residual_mm',[]),3))
    (w/'history.json').write_text(json.dumps(stats,indent=2))
