"""Geometric camera-side correction. Use with R5.4C.1 direction.py."""
from direction import *
from pathlib import Path
import sys

def mirror(pos,center,side):
    return pos-2*np.dot(pos-center,side)*side

def run(w,source):
    cfg=config()
    g=dict(np.load(w/'geometry.npz'));p=dict(np.load(w/'pose.npz'))
    q=dict(np.load(w/'src/C.npz'));old=q['camera'].copy()
    cache=MeshCache(source)
    W=p['root'][:,None]@p['pose'];head=cfg['head']
    upper=np.unique(g['tri'][np.isin(g['slots'],cfg['upper_slots'])])
    hair=np.isin(upper,np.unique(g['tri'][np.isin(g['slots'],[0,10,11,12])]))
    records=[]
    for k in [1,3]:
        ix=np.flatnonzero(q['shot']==k);m=W[ix]
        front=optical_axis(*[m[:,j,:3,3] for j in cfg['shoulders']])
        side,up,facing=camera_basis(front,0)
        ctr=np.median(m[:,head,:3,3],axis=0);ctr[2]=1.16
        was=old[ix[0],:3];pos=mirror(was,ctr,side)
        B=camera_basis(front+30,10)
        np.testing.assert_allclose(unit(pos-ctr),B[2],atol=1e-7)
        assert (was-ctr)@side>0 and (pos-ctr)@side<0
        preset=cfg['nc']['C'].copy();preset.update(head_gain=.72,eye_gain=.4)
        changes=aim(m,g['rest'],None,pos,cfg,preset,False)
        for j,b in enumerate(q['joints'][:3]):
            q['local'][ix,j]=local_delta(m[:,b],p['basis'][ix,b],changes[b])
            q['delta'][ix,j]=changes[b]
        edges=[]
        for t,i in enumerate(ix):
            pts=cache[i][upper].copy();h=m[t,head,:3,3]
            pts[hair]=(pts[hair]-h)@changes[head][t].T+h
            u=(pts-pos)@B.T
            xy=-u[:,:2]/u[:,2,None]
            edges.append([xy[:,0].min(),xy[:,0].max(),xy[:,1].max()])
        lo,hi,top=np.array(edges).T
        mid=blur(.5*(lo+hi),3,mode='nearest')
        maxw=np.maximum(hi-mid,mid-lo)*2/(cfg['frame_aspect']*.95)
        span=1/old[ix,12];dt=abs(ix[:,None]-ix)
        anticipate=np.max(maxw[:,None]-.0026*dt,0)
        z=np.maximum(span,np.maximum(maxw,blur(anticipate,4,mode='nearest')+.0035))
        cy=np.maximum(blur(top,6,mode='nearest')-z*.435,top-z*.459)
        q['camera'][ix]=np.c_[np.tile(np.r_[pos,B.ravel()],(len(ix),1)),1/z,mid/z,cy/z]
        records.append(dict(shot=k,front_world=front,before=was.tolist(),after=pos.tolist(),center=ctr.tolist(),side=side.tolist(),forward=facing.tolist(),old_yaw=front-30,new_yaw=front+30,owner=-30,elevation=10,adjusted=int((span!=z).sum()),max_widen_pct=100*float(max(z/span)-1)))
    np.savez(w/'C.npz',**q)
    (w/'orbit.json').write_text(json.dumps(records,indent=2));print(records)
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
