"""Evaluate physical and screen-space motion in each edit, never smooth across a cut."""
import csv,sys,json
import numpy as np
from pathlib import Path
from cinema import read,unpack

def ranges(flag):
    edges=np.flatnonzero(np.diff(np.r_[0,flag,0]))
    return [[int(i+1),int(j)] for i,j in edges.reshape(-1,2)]

def dynamics(x,cuts):
    rows=np.split(x,cuts-1)
    result=[]
    for n in (1,2,3):
        delta=np.concatenate([np.diff(v,n,axis=0) for v in rows if len(v)>n])
        result.append(np.round(np.percentile(np.linalg.norm(delta,axis=1),[50,95,100]),6).tolist())
    return result

def audit(folder,tracks,profile,out):
    g=np.load(folder/'geometry.npz')
    X=np.load(folder/'mesh.npy','r')
    rig=np.load(folder/'rig.npz')
    def ids(sets):return np.unique(g['tri'][np.isin(g['slots'],sets)])
    face=ids(profile['face'])
    skull=ids(profile['face']+profile['hair'])
    eyes=ids(profile['maskEyes'])
    hands=[list(rig['names']).index(k) for k in ('wristL','wristR')]
    wrists=rig['world'][:,:,:3,3][:,hands]
    t=dict(np.load(tracks))
    bar=np.load('stage.npz')
    panels=bar['x'][:,np.unique(bar['tri'][bar['idx']<4])]
    report={}
    for k in sorted(a.split('_')[0] for a in t if a.endswith('_P')):
        tr={a.split('_',1)[1]:v for a,v in t.items() if a.startswith(k+'_')}
        cuts=tr['cuts']
        pos,R,lens,angles=unpack(tr['P'],profile['sensor'])
        rows=[]
        for i,(M,V) in enumerate(zip(tr['P'].astype('f'),X)):
            def project(v):
                a=v@M[[0,1,3],:3].T+M[None,[0,1,3],3]
                a[:,:2]/=a[:,2:]
                a[:,:2]*=[.5,-.5]
                a[:,:2]+=.5
                return a
            w=project(V)
            x,y,z=w.T
            bounds=[x.min(),x.max(),y.min(),y.max()]
            full=min(bounds[0],1-bounds[1],bounds[2],1-bounds[3])
            u,v,d=w[face].T
            left,right,top,bottom=profile['safe']
            screen=min(u.min(),1-u.max(),v.min(),1-v.max())
            safe=min(u.min()-left,right-u.max(),v.min()-top,bottom-v.max())
            eye=w[eyes].mean(0)
            hx=project(wrists[i])[:,0]
            f=lens[i]*.001
            focus=tr['focus'][i]
            coc=0 if not tr['stops'][i] else f*f*abs(w[eyes,2]-focus)/(tr['stops'][i]*w[eyes,2]*(focus-f))
            flags=(x>=0)&(x<=1)&(y>=0)&(y<=1)
            rows.append([i+1,lens[i],*angles[i],eye[2],*bounds,full,y[skull].min(),screen,safe,
                         *eye[:2],np.ptp(v),flags.mean(),hx.min(),hx.max(),z.min(),project(panels[i])[:,2].min(),
                         np.ptp(d)/d.min(),abs(focus-eye[2]),np.max(coc)*1920000/profile['sensor']])
        fields='frame mm yaw pitch roll eye_depth left right top bottom margin hair_top face_margin ui eye_x eye_y face_height vertices wrist_min wrist_max nearest bar_depth depth_spread focus_offset eye_coc'.split()
        np.savetxt(out/(k+'.csv'),rows,delimiter=',',header=','.join(fields),comments='',fmt='%.6f')
        r=dict(zip(fields,np.asarray(rows).T))
        q=lambda name:np.round(np.percentile(r[name],[0,50,100]),5).tolist()
        scale=r['face_height']
        counts=lambda a:int(np.sum(a))
        events=[]
        for c in cuts:
            events.append([int(c),round(float(scale[c-1]/scale[c-2]),2),round(float(np.hypot(r['eye_x'][c-1]-r['eye_x'][c-2],r['eye_y'][c-1]-r['eye_y'][c-2])),3)])
        report[k]=dict(frames=len(rows),cuts=events,full=ranges(r['margin']>=0),full03=ranges(r['margin']>=.03),
              entire=counts(r['margin']>=0),face_out=counts(r['face_margin']<0),ui_out=counts(r['ui']<0),
              wrists_out=counts((r['wrist_min']<0)|(r['wrist_max']>1)),hair_out=counts(r['hair_top']<0),
              stats={name:q(name) for name in ['mm','yaw','pitch','roll','eye_depth','face_height','hair_top','vertices','nearest','bar_depth','depth_spread','focus_offset','eye_coc']},
              travel=dynamics(pos,cuts),angle=dynamics(angles,cuts),
              screen=dynamics(np.c_[r['eye_x']*1080,r['eye_y']*1920],cuts),scale=dynamics(np.log(scale[:,None]),cuts))
        print(k,report[k]['full'],report[k]['ui_out'],flush=True)
    (out/'metrics.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':
    folder,tracks,actor,out=sys.argv[1:]
    audit(Path(folder),tracks,read(actor),Path(out))
