"""Predict local skinning differences and avoid unsafe arcs with pose-specific proxies."""
import numpy as np
from motion import forward,norm,influence,vertices
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter1d as blur,maximum_filter1d

def predict(g,p,plan,joints):
    ids=plan['ids'][joints]
    pose=forward(g,p,ids,plan['delta'][:,joints])
    changes=p['root'][:,None]@(pose-p['mats'][:,ids])@np.linalg.inv(g['rest'][ids])
    v,b,w=g['weights'].T
    selected=np.flatnonzero(influence(g,ids)>0.)
    out=np.zeros((len(pose),len(selected),3),dtype='f')
    for j,bone in enumerate(ids):
        match=b==bone
        ii=v[match].astype(int)
        sub=np.searchsorted(selected,ii)
        d=changes[:,j,:3]
        delta=g['base'][ii]@d[:,:,:3].transpose(0,2,1)+d[:,None,:,3]
        out[:,sub]+=w[match,None]*delta
    return selected,out

def tune(w,g,p,c,plan):
    """Temporal smoothing is asymmetric in space. One tail can react without braking its twin."""
    X=np.load(w/'A/mesh.npy','r')
    scales=np.ones(plan['delta'].shape[:2],dtype='f')
    records=[]
    for label,profile in c['families'].items():
        if 'proximity' not in profile:continue
        proxy=profile['proximity']
        sel=plan['groups']==label
        body=vertices(g,c['slots']['arm']+c['slots']['skin'])
        body=body[g['base'][body,2]>1.05]
        body=body[influence(g,plan['ids'][sel])[body]==0]
        trees=[cKDTree(row[body[::3]]) for row in X]
        for root in np.unique(plan['roots'][sel]):
            match=sel&(plan['roots']==root)
            ids,offset=predict(g,p,plan,match)
            end=plan['ids'][match&(plan['level']>=proxy['start_level'])]
            keep=influence(g,end)[ids]>.68
            base=X[:,ids[keep]]
            delta=offset[:,keep]
            def distance(x):
                return np.array([tree.query(pts,workers=1)[0].min()*1000 for pts,tree in zip(x,trees)])
            initial=distance(base)
            before=distance(base+delta)
            # Do not penalize inherited proximity. Check intermediate arcs as well.
            nearest=np.minimum(before,distance(base+.6*delta))
            threshold=np.minimum(initial*.87,proxy['radius_mm'])
            danger=np.clip((threshold-nearest)/proxy['threshold_mm'],0.,1.)
            # A response window avoids a discontinuity on the first risky frame.
            slow=blur(maximum_filter1d(danger,5),1.5,mode='nearest')
            f=1.-slow[:,None]*np.linspace(.48,.86,match.sum())[None,:]
            scales[:,match]=f
            plan['delta'][:,match]*=f[:,:,None]
            after=distance(base+predict(g,p,plan,match)[1][:,keep])
            records.append(dict(root=int(root),frames=int(np.count_nonzero(danger)),lowest=float(f.min()),
                         min_mm=[round(float(x.min()),3) for x in [initial,before,after]]))
    plan['guard']=scales
    return records
