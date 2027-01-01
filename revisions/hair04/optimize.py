"""Coarse to fine robust multi-view fit. No dependency on a renderer."""
import numpy as np
from scipy.optimize import least_squares
from scipy.spatial import cKDTree
from alignment import project
from geometry import describe, deform


def controls(z):
    return dict(tip_mm=z[:3].tolist(),lift_mm=float(z[3]),separation_mm=float(z[4]),
                rotation_deg=[0,float(z[5]),0],curve_mm=[float(z[6]),float(z[7]),0],
                thickness=[1,float(1+z[8]),float(1+z[9])])


def spans(p, edges, ys):
    """Horizontal scanline intersections of the projected patch."""
    a,b=p[edges[:,0]],p[edges[:,1]]
    d=b-a
    t=(ys[:,None]-a[:,1])/np.where(abs(d[:,1])>1e-8,d[:,1],np.nan)
    good=(t>=0)&(t<=1)
    x=a[:,0]+t*d[:,0]
    low=np.where(good,x,np.inf).min(axis=1)
    high=np.where(good,x,-np.inf).max(axis=1)
    closest=p[abs(ys[:,None]-p[:,1]).argmin(1),0]
    return np.where(good.any(1)[:,None],np.column_stack((low,high)),closest[:,None])


def solve(mesh,cfg,fit,group,strength=1.):
    name=group['id']
    local=describe(mesh,group)
    x,ids=mesh['x'],group['vertices']
    reverse=np.full(len(x),-1,int)
    reverse[ids]=np.arange(len(ids))
    edges=reverse[mesh['edges']]
    edges=edges[(edges>=0).all(1)]
    p=local['p']
    original=np.linalg.norm(p[edges[:,0]]-p[edges[:,1]],axis=1)
    stable=original>1e-5
    other=np.unique(mesh['faces'][~np.isin(mesh['slots'],cfg.get('exclude',[]))])
    tree=cKDTree(x[np.setdiff1d(other,ids)])
    clearance=tree.query(p)[0]
    active=local['u']>.5
    if not active.any() or not stable.any():
        return {'fallback':'no free patch'},{}
    head=x[np.unique(mesh['faces'][np.isin(mesh['slots'],cfg['face'])])]
    diameter=np.ptp(head[:,0]) if len(head) else local['length']
    free=local['length']*(1-group.get('anchor',.2))
    radius=np.percentile(np.linalg.norm(local['radial'][active],axis=1),75)
    room=np.percentile(clearance[active],65)
    # Travel within half a local diameter plus free space, capped by head and arc.
    reach=min(diameter/12,free/6,radius+room)*1000
    if reach<.1 or radius<1e-6:
        return {'fallback':'insufficient clearance'},{}
    angle=np.degrees(np.arctan(reach*.001/free))
    thick=min(.09,room/(radius*3))
    bounds=np.array([reach,reach,reach*.55,reach/5,reach/3,angle*.55,
                     reach*.53,reach*.53,thick,thick])
    views=[]
    for i,(v,f) in enumerate(zip(cfg['views'],fit)):
        if name not in v.get('traces',{}):
            continue
        trace=np.array(v['traces'][name],float)
        tip=v.get('tips',{}).get(name)
        if tip and reverse[tip[0]]<0:
            raise ValueError('tip outside patch')
        uncertainty=max(1.,f['uncertainty_px'])
        confidence=v.get('confidence',1.)
        if (confidence<=0 or (f.get('landmarks',0)<3 and not v.get('calibrated'))):
            continue
        # Optional traces of known occluders [hair vertex, fixed vertex, front sign].
        orders=v.get('order',{}).get(name,[])
        views.append((i,v,f['camera'],trace,tip,uncertainty/np.sqrt(confidence),orders))
    train=[a for a in views if not a[1].get('holdout')]
    test=[a for a in views if a[1].get('holdout')]
    if len(train)<2 or not test or np.ptp([a[2][0] for a in train])<10:
        return {'fallback':'insufficient independent views'},{}

    def observation(points,item):
        i,v,cam,trace,tip,sigma,orders=item
        px=project(points,cam,cfg,v)
        pred=spans(px,edges,trace[:,0])
        target=trace[:,1:]
        intersection=np.maximum(0,np.minimum(pred[:,1],target[:,1])-np.maximum(pred[:,0],target[:,0]))
        union=np.maximum(pred[:,1],target[:,1])-np.minimum(pred[:,0],target[:,0])
        diff=pred-target
        # Gap from the inside edge to a fixed facial midline.
        inner=1 if np.mean(target)<cam[2] else 0
        gap=diff[:,inner]
        hit=intersection/np.maximum(union,1)
        landmark=px[reverse[tip[0]],:2]-tip[1:] if tip else np.empty(0)
        order=[]
        for a,b,sign in orders:
            if reverse[a]<0 or reverse[b]>=0:
                raise ValueError('invalid ordering pair')
            order.append(max(0,sign*(px[reverse[a],2]-project(x[[b]],cam,cfg,v)[0,2])*1000))
        residual=np.r_[diff.ravel(),2*(1-hit),gap*.5,landmark*1.6,order]/sigma
        metrics=dict(boundary_px=float(abs(diff).mean()),strip_iou=float(hit.mean()),
                     gap_px=float(abs(gap).mean()),width_error_px=float(abs(diff[:,1]-diff[:,0]).mean()),
                     landmark_px=float(np.linalg.norm(landmark)) if tip else None,
                     wrong_order=sum(bool(o) for o in order))
        return residual,metrics

    def objective(z):
        q=deform(local,controls(z))
        stretch=np.linalg.norm(q[edges[:,0]]-q[edges[:,1]],axis=1)[stable]/original[stable]-1
        collision=np.maximum(0,np.minimum(clearance,.003)-tree.query(q)[0])
        return np.concatenate([observation(q,item)[0] for item in train]+[
            z/bounds*.9,stretch*4,collision*850,((q-p)[local['u']==0]*1e5).ravel(),
            ((q-p)*8).ravel()])

    def evaluate(z):
        q=deform(local,controls(z),strength)
        return {part:{str(item[0]):observation(q,item)[1] for item in data}
                for part,data in [('train',train),('held',test)]}
    zero=np.zeros(10)
    baseline=evaluate(zero)
    result=dict(bounds=bounds.tolist(),A=baseline,diameter_m=float(diameter),
                radius_m=float(radius),clearance_m=float(room),free_m=float(free))
    accepted={}
    for key,stages in [('B',([0,1,2],list(range(6)))),('C',([6,7],[6,7,8,9])),('D',())]:
        if key=='D':
            if not accepted:
                break
            stages=[sorted({i for parent in accepted for i in
                            (range(6) if parent=='B' else range(6,10))})]
        z=sum((v for v in accepted.values()),zero.copy()) if key=='D' else zero.copy()
        for indices in stages:
            def residual(y):
                a=z.copy()
                a[indices]=bounds[indices]*y
                return objective(a)
            r=least_squares(residual,z[indices]/bounds[indices],bounds=(-1,1),
                            loss='soft_l1',f_scale=1.5,max_nfev=32)
            z[indices]=r.x*bounds[indices]
        trial=evaluate(z)
        def score(m):
            return m['boundary_px']+.4*m['gap_px']+2*(1-m['strip_iou'])+.25*(m['landmark_px'] or 0)
        def gain(part):
            return np.mean([score(baseline[part][idx])-score(m) for idx,m in trial[part].items()])
        # Reject a single-view gain, subpixel changes and large held-out losses.
        support=sum(score(baseline['train'][str(i)])-score(trial['train'][str(i)])>sigma*.45
                    for i,_,_,_,_,sigma,_ in train)
        reliable=(gain('train')>.75 and gain('held')>.35 and support>=2 and
                  all(score(trial['held'][str(i)])<=score(baseline['held'][str(i)])+sigma
                      for i,_,_,_,_,sigma,_ in test))
        result[key]=dict(metrics=trial,train_gain=float(gain('train')),held_gain=float(gain('held')),
                         support=int(support),proposed=controls(z),reliable=bool(reliable))
        if reliable:
            accepted[key]=z
    return result,{k:controls(z) for k,z in accepted.items()}
