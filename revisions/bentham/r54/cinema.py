"""Perspective camera tracks. Y forward from subject, Z up, metric world."""
import json,sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import PchipInterpolator
from scipy.spatial.transform import Rotation

def denoise(v,sigma):
    return gaussian_filter1d(v,sigma,axis=0,mode='nearest')

def smooth_keys(x,y,f):
    # Piecewise monotone interpolation, short symmetric shutter on controls.
    v=PchipInterpolator(x,y)(f)
    return denoise(v,2.6)

def axes(angles):
    y,p,r=np.deg2rad(angles).T
    s,c=np.sin,np.cos
    z=np.c_[s(y)*c(p),c(y)*c(p),s(p)]
    x=np.c_[-c(y),s(y),y*0]
    u=np.cross(z,x)
    return np.stack([x*c(r[:,None])+u*s(r[:,None]),u*c(r[:,None])-x*s(r[:,None]),z],axis=1)

def unpack(P,sensor):
    lens=np.linalg.norm(P[:,1,:3],axis=1)*sensor/2
    rows=P[:,[0,1,3],:].astype(float)
    loc=np.linalg.solve(rows[:,:,:3],-rows[:,:,3:])[:,:,0]
    rot=rows[:,:,:3]/np.linalg.norm(rows[:,:,:3],axis=2,keepdims=True)
    rot[:,2]*=-1
    x,u,z=rot.transpose(1,0,2)
    angles=np.rad2deg(np.c_[np.arctan2(z[:,0],z[:,1]),np.arcsin(z[:,2]),np.arctan2(x[:,2],u[:,2])])
    return loc,rot,lens,angles

def project(loc,rot,lens,profile):
    n,f=profile['near'],profile['far']
    P=np.zeros((len(rot),4,4))
    P[:,:3,:3]=rot
    P[:,:3,3]=-np.einsum('nij,nj->ni',rot,loc)
    P[:,3]=-P[:,2]
    P[:,2]=P[:,3]*(f+n)/(f-n)
    P[:,2,3]-=2*n*f/(f-n)
    P[:,1]*=2*lens[:,None]/profile['sensor']
    P[:,0]*=2*lens[:,None]/profile['sensor']/profile['aspect']
    return P

def match_cues(plan,music,allow=1):
    # Snap internal shot boundaries only. Adjacent shots share an exclusive endpoint.
    from copy import deepcopy
    shots=deepcopy(plan)
    events=np.array(music['beats']+music['accents'])
    for prev,nextshot in zip(shots,shots[1:]):
        a,b=prev[2][-1],nextshot[2][0]
        if a[0]!=b[0]:raise ValueError("Shot gap")
        if len(events):
            t=int(events[np.argmin(abs(events-b[0]))])
            if abs(t-b[0])<=allow:a[0]=b[0]=t
    return shots

def compile_tracks(rig,actor,config,music):
    P=rig['cam'].astype(float)
    F=len(P)
    sensor=actor['sensor']
    h=actor['height']
    names=list(rig['names'])
    def group(roles):
        return rig['world'][:,:,:3,3][:,[names.index(n) for n in roles]].mean(1)
    eye=group(actor['eyes'])
    body=group(actor['body'])
    loc,rot,lens,angles=unpack(P,sensor)
    if abs(project(loc,rot,lens,actor)-P).max()>2e-5:raise ValueError("Check sensor, shift, clip, and aspect")
    def pack(pos,R,mm,cuts,stops,original=False):
        depth=np.einsum('ni,ni->n',R[:,2],pos-eye)
        q=Rotation.from_matrix(R.transpose(0,2,1)).as_quat()[:,[3,0,1,2]]
        for i in range(1,F):
            if q[i]@q[i-1]<0:q[i]*=-1
        focus=depth.copy()
        for l,r in zip([1]+cuts,cuts+[F+1]):
            focus[l-1:r-1]=denoise(depth[l-1:r-1],1.3)
        return dict(loc=pos,rot=R,lens=mm,quat=q,focus=focus,stops=stops,cuts=np.array(cuts,int),
                    P=P if original else project(pos,R,mm,actor))
    out={'A':pack(loc,rot,lens,[],lens*0,True)}
    b=config['refine']
    def blur(x):return denoise(x,b['sigma'])
    e=blur(angles)
    e[:,2]*=b['roll']
    r=axes(e)
    v=np.einsum('nij,nj->ni',rot,eye-loc)
    span=blur(-v[:,2]*sensor/lens)*b['padding']
    mm=np.interp(span/h,[.50,1.],b['lens'][::-1])
    off=blur(v[:,:2])
    pos=blur(eye)-r[:,0]*off[:,0:1]*.68-r[:,1]*off[:,1:2]*1.35+r[:,2]*(span*mm/sensor)[:,None]
    out['B']=pack(pos,r,mm,[],np.full(F,22.))
    for label,track in config['tracks'].items():
        shots=match_cues(track,music)
        if shots[0][2][0][0]!=1 or shots[-1][2][-1][0]!=F:raise ValueError("Coverage")
        values=[];cuts=[]
        for i,(_,_,keys) in enumerate(shots):
            if i:cuts.append(keys[0][0])
            t=np.arange(keys[0][0],keys[-1][0]+1)
            params=smooth_keys([a[0] for a in keys],[a[1:-1]+[config['presets'][a[-1]]] for a in keys],t)
            values.append(params[:-1] if i<len(shots)-1 else params)
        controls=np.concatenate(values)
        span=controls[:,0]*h
        R=axes(controls[:,1:4])
        u,v,mm=controls[:,4:].T
        # Transition from the face to a stable torso axis with increasing field height.
        mix=np.clip((span/h-.48)/.72,0,1)[:,None]
        center=denoise(eye,5.5)*(1-mix)+denoise(body,8)*mix
        center[:,2]=denoise(eye[:,2],6)
        pos=center+span[:,None]*(R[:,2]*mm[:,None]/sensor-R[:,0]*(u-.5)[:,None]*actor['aspect']+R[:,1]*(v-.5)[:,None])
        out[label]=pack(pos,R,mm,cuts,np.interp(span/h,[.4,.75,1.2],[18,15,11]))
    return out

def read(p):
    return json.loads(Path(p).read_text())

if __name__=='__main__':
    rig,actor,plan,cues,out=sys.argv[1:]
    tracks=compile_tracks(np.load(rig),read(actor),read(plan),read(cues)['music'])
    np.savez(out,**{k+'_'+n:v for k,t in tracks.items() for n,v in t.items()})
