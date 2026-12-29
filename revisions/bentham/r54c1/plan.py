"""Plan the two shot families independently from evaluated pose and surface caches."""
from direction import *
import sys
def create(w,source):
    cfg=config();t=json.loads((w/'timeline.json').read_text())
    g=dict(np.load(w/'geometry.npz'));p=dict(np.load(w/'pose.npz'))
    assert np.array_equal(g['names'],p['names'])
    frames=np.array(t['shot']);N=len(frames)
    world=p['root'][:,None]@p['pose']
    regions=groups(g,cfg);cache=MeshCache(source)
    head=cfg['head'];left,right=cfg['shoulders']
    joints=[head,*cfg['eyes'],left,right]
    crown=np.unique(g['tri'][np.isin(g['slots'],cfg['hair_slots']+[0])])
    upper=np.unique(g['tri'][np.isin(g['slots'],cfg['upper_slots'])])
    span0=cfg['minimum_nc_span'];aspect=cfg['frame_aspect']
    report=[]
    for tag in 'ABCD':
        cam=np.zeros((N,15));q=np.zeros((N,len(joints),3,3));local=q.copy()
        for k in np.unique(frames):
            ix=np.flatnonzero(frames==k);W=world[ix];cu=k in cfg['portrait']
            front=optical_axis(W[:,left,:3,3],W[:,right,:3,3])
            v=cfg['cu' if cu else 'nc'][tag]
            yaw=v['angles'][k//2] if cu else front+v['angle']
            B=camera_basis(yaw,v['elevation'])
            span=v.get('span',span0)
            center=np.median(W[:,head,:3,3],axis=0)
            center[2]=1.41 if cu else 1.16
            for iteration in range(1 if cu else 3):
                distance=span*v['lens']/cfg['sensor']
                pos=center+B[2]*distance
                delta=aim(W,g['rest'],p['basis'][ix],pos,cfg,v,cu)
                a=np.zeros(len(ix))
                if cu and k>0:
                    hand=W[:,cfg['wrists'][0],:3,3];face=W[:,head,:3,3]
                    diff=(hand-face)@B.T
                    a=np.radians(v['arm'])*blur(np.clip((diff[:,1]+.23)/.14,0,1),2)
                delta[left]=turn(a[:,None]*B[0])
                delta[right]=turn(np.zeros((len(ix),3)))
                if cu and k==0:
                    delta[right]=turn(np.outer(np.ones(len(ix)),np.radians(v['right_arm'])*(B[0]+.35*B[1])))
                bounds=[]
                for r,i in enumerate(ix):
                    x=cache[i];ids=crown if cu else upper
                    pts=x[ids].copy()
                    hi=world[i,head,:3,3]
                    mask=np.isin(ids,crown) if not cu else slice(None)
                    pts[mask]=(pts[mask]-hi)@delta[head][r].T+hi
                    u=(pts-pos)@B.T
                    xy=u[:,:2]*(-distance/u[:,2,None])
                    bounds.append([xy[:,0].min(),xy[:,0].max(),xy[:,1].max()])
                lo,hi,top=np.array(bounds).T
                if not cu and iteration<2:
                    desired=blur(.5*(lo+hi),4,mode='nearest')
                    extent=max(np.max(desired-lo),np.max(hi-desired))
                    span=max(span0,2*extent/(aspect*.953))
            # Keep a constant lens and a gently moving optical centre.
            mid=blur((lo+hi)*.5,5 if cu else 4,mode='nearest')
            if cu:
                mid=mid*.88+(-.018 if k==0 else .027)
                spans=np.full(len(ix),span)
            else:
                # Smooth upper envelope: reserve room ahead of the widest poses.
                minimum=np.maximum(hi-lo,2*np.maximum(hi-mid,mid-lo))/(aspect*.955)
                ii=np.arange(len(ix))
                target=np.maximum(minimum[:,None]-.0068*abs(ii[:,None]-ii),span0).max(0)
                spans=np.maximum(blur(target,5,mode='nearest')+.013,minimum)
                mid=blur(.5*(lo+hi),3,mode='nearest')
            limitx=spans*aspect*(.443 if cu else .483)
            mid=np.clip(mid,hi-limitx,lo+limitx)
            y=blur(top,6,mode='nearest')-spans*(.418 if cu else .435)
            y=np.maximum(y,top-spans*.459)
            cam[ix,:3]=pos;cam[ix,3:12]=B.ravel();cam[ix,12]=distance/spans
            cam[ix,13:15]=np.c_[mid,y]/spans[:,None]
            for j,b in enumerate(joints):
                q[ix,j]=delta[b];local[ix,j]=local_delta(W[:,b],p['basis'][ix,b],delta[b])
            report.append([tag,int(k),float(front),float(yaw),v['elevation'],v['lens'],float(spans.mean()),float(np.max(np.maximum(hi-mid,mid-lo)/(aspect*spans)))])
            print(tag,k,round(yaw,1),round(span,3),flush=True)
        np.savez(w/f'{tag}.npz',camera=cam,delta=q,local=local,joints=joints,shot=frames)
    (w/'plan.json').write_text(json.dumps(report,indent=1))
if __name__=='__main__':create(*map(Path,sys.argv[1:]))
