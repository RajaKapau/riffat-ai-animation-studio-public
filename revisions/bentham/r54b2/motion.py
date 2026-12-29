"""Carrier-local distributed dynamics on authored FK. Source units metres / seconds."""
from pathlib import Path
import sys,re,json
import numpy as np
from scipy.ndimage import gaussian_filter1d as blur
from scipy.spatial.transform import Rotation
here=Path(__file__).resolve().parent
for d in [here/'legacy',here.parent/'r54b',here.parent/'r54b1']:
    if d.exists():sys.path.append(str(d))
from dynamics import paths,motion_field,unit,limit_vector,spring,compose
from guides import propagate
from hair import stable,local_transform,graph,vertices
from strain import project

def read_cfg():
    return json.loads((here/'profiles/bentham.json').read_text())
def inputs(w):
    return dict(np.load(w/'geometry.npz')),dict(np.load(w/'approved.npz'),mats=np.load(w/'A/poses.npz')['mats'])
def norm(v):return np.linalg.norm(v,axis=-1)
def influence(g,ids):
    v,b,wt=g['weights'].T
    return np.bincount(v.astype(int),weights=wt*np.isin(b,ids),minlength=len(g['base']))
def classify(g,profile):
    """Find weighted routes, their carrier and the unlocked distal section."""
    used=set()
    active=np.bincount(g['weights'][:,1].astype(int),minlength=len(g['names']))
    names=g['names'].tolist()
    for label,k in profile['families'].items():
        joints=[j for j,s in enumerate(names) if re.match(k['pattern'],s) and active[j]]
        routes=paths(g['parent'],joints)
        if not routes:raise ValueError('unmatched '+label)
        selected=[]
        for j,path in routes.items():
            if len(path)<=k['first']:continue
            if j in used or any(x in names[j] for x in profile['protected']):raise ValueError(names[j])
            if g['constraints'][j] or g['locks'][j].any() or not g['quaternion'][j]:raise ValueError('review '+names[j])
            mount=names.index(k['mount']) if k['mount'] else int(g['parent'][path[0]])
            if mount<0:raise ValueError('missing carrier')
            selected.append([j,mount,len(path)-k['first']-1,path[0]])
            used.add(j)
        if not selected:raise ValueError('empty distal section')
        yield label,np.asarray(selected,dtype=int)
def dot(a,b):return np.sum(a*b,axis=-1,keepdims=True)
def forward(g,p,ids,rv):
    """Predict posed frames in armature space from post-multiplied local increments."""
    out=p['mats'][:,ids].astype(float)
    out[:,:,:3,:3]@=Rotation.from_rotvec(rv.reshape(-1,3)).as_matrix().reshape(out.shape[:2]+(3,3))
    index={j:i for i,j in enumerate(ids)}
    old=p['mats'][:,ids].astype(float)
    order=paths(g['parent'],ids)
    for j in sorted(order,key=lambda j:len(order[j])):
        i=index[j];k=index.get(g['parent'][j])
        if k is not None:
            out[:,i]=out[:,k]@np.linalg.inv(old[:,k])@out[:,i]
    return out
def drive(g,p,rows,k,preset,tag,fps):
    ids,mount,level,roots=rows.T
    if np.any(level>=len(k['degrees'])):raise ValueError('match profile to chain depth')
    rest=g['rest']
    piv=rest[ids,:3,3];tips=piv+rest[ids,:3,1]*g['length'][ids,None]
    directions=rest[ids,:3,1]
    count=len(ids)
    load=np.empty((len(p['mats']),count,3));gate=np.empty(load.shape[:2])
    basis=np.empty((*load.shape,3))
    for carrier in np.unique(mount):
        idx=np.flatnonzero(mount==carrier)
        H=local_transform(g,p,g['names'][carrier])
        world=p['root'][:,None]@p['mats'][:,ids[idx]]
        basis[:,idx]=np.linalg.inv(H[:,None,:3,:3])@world[:,:,:3,:3]
        # Use the actual posed equilibrium, not just the PMX bind direction.
        points=np.median((np.linalg.inv(H[:,None])@world)[:,:,:3,3]+
                         basis[:,idx][...,:,1]*g['length'][ids[idx],None],axis=0)
        a,guard=motion_field(H,points,rest[carrier,:3,3],fps,k['gravity'],1.)
        if preset.get('drag') and k['kind']=='floating':
            track=H[:,None,:3,3]+np.einsum('fij,kj->fki',H[:,:3,:3],points)
            velocity=np.gradient(blur(track,1.12,axis=0),axis=0)*fps
            a-=preset['drag']*(velocity@H[:,:3,:3])
        load[:,idx]=a
        gate[:,idx]=guard[:,None]
    # Retain a fraction of long tilts. A resting ornament returns to its design.
    a=load-.64*blur(load,7.5,axis=0,mode='nearest')
    a+=.28*(a-blur(a,2.1,axis=0,mode='nearest'))
    length=level+1.
    free=length/len(k['degrees'])
    side=np.sign(piv[:,0])
    hz=k['hz']*preset['rate']*(1.06-.12*free+.036*side)
    damp=np.full(count,k['damping']*preset['damping'])
    z=limit_vector(a/k['load_scale'],2.2)
    # Spatial guidance along each route in the common attachment frame.
    index={j:i for i,j in enumerate(ids)}
    if k['kind']!='pivot':
        for i in np.argsort(level):
            u=index.get(g['parent'][ids[i]])
            if u is not None:z[:,i]=.74*z[:,i]+.26*z[:,u]
    field=propagate(z,hz,damp,preset['lag'],int(level.max()+1),preset['mode'],fps)
    u=field[:,np.arange(count),level]
    if preset['echo']:
        u+=preset['echo']*(spring(z,hz*1.37,damp+.06,fps,8)-spring(z,hz*.74,damp+.11,fps,8))*free[None,:,None]
    lever=unit(basis[:,:,:,1])
    if k['axis'] is not None:
        meridian=np.tile(k['axis'],(count,1)).astype(float)
    else:
        meridian=tips-rest[mount,:3,3]
        meridian[:,2]=0
    normal=unit(meridian-lever*dot(lever,meridian))
    scalar=dot(u,normal)
    tangent=u-normal*scalar
    lift=k['normal'][0]*np.maximum(scalar,0)+k['normal'][1]*np.minimum(scalar,0)
    bend=k['shear']*tangent+normal*lift
    torque=np.cross(lever,bend)
    limits=np.radians(np.asarray(k['degrees'])[level]*k['gain'][tag])
    local=np.einsum('fki,fkij->fkj',limit_vector(torque,1.),basis)
    angles=local*limits[None,:,None]*(.12+.88*gate[:,:,None])
    return angles,limits
def solve(g,p,c,tag):
    presets=c['versions']
    if tag not in presets or tag=='A':raise ValueError(tag)
    groups=[];blocks=[];caps=[];mapping=[];penalty=[]
    for name,rows in classify(g,c):
        k=c['families'][name]
        rv,lim=drive(g,p,rows,k,presets[tag],tag,c['fps'])
        blocks.append(rv);caps.extend(lim);groups.extend([name]*len(rows))
        mapping.extend(rows);penalty.extend([k['strain']]*len(rows))
    ids,carriers,level,roots=np.asarray(mapping).T
    rv=np.concatenate(blocks,axis=1)
    rv=project(g,ids,rv,np.array(caps)[None,:],np.array(penalty))
    return dict(ids=ids,carriers=carriers,level=level,roots=roots,groups=np.array(groups),
                delta=rv,limits=np.array(caps),names=g['names'][ids])
def finish(p,plan):
    plan['rot']=compose(p['rot'][:,plan['ids']],plan['delta']).astype('f')
    if not np.isfinite(plan['rot']).all():raise ValueError('invalid quaternion')
    return plan
