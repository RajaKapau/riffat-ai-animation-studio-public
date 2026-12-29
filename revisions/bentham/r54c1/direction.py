"""Camera basis, bounded rotation solver and pose-space operators. Angles in degrees."""
from pathlib import Path
import numpy as np,json
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter1d as blur
here=Path(__file__).resolve().parent
def config():return json.loads((here/'profiles/direction.json').read_text())
def norm(v):return np.linalg.norm(v,axis=-1,keepdims=True)
def unit(v):return v/np.maximum(norm(v),1e-10)
def turn(v):return Rotation.from_rotvec(np.asarray(v)).as_matrix()
def vector(v):return Rotation.from_matrix(v).as_rotvec()
def apply(M,x):return np.einsum('...ij,...j->...i',M,x)
def towards(u,v):
    a=unit(u);b=unit(v);axis=np.cross(a,b)
    return unit(axis)*np.arctan2(norm(axis),(a*b).sum(-1,keepdims=True))
def limit(x,d):
    return x*np.minimum(1,np.radians(d)/np.maximum(norm(x),1e-10))
def camera_basis(yaw,elevation):
    y,p=np.radians([yaw,elevation])
    right=np.array([-np.cos(y),np.sin(y),0])
    back=np.array([np.sin(y)*np.cos(p),np.cos(y)*np.cos(p),-np.sin(p)])
    return np.stack([right,np.cross(back,right),back])
def optical_axis(left,right):
    d=right-left
    return np.degrees(np.median(np.unwrap(np.arctan2(-d[:,1],d[:,0]))))
def local_delta(world,basis,delta):
    # Delta acts about the current joint, not the armature origin.
    r=world[:,:3,:3]
    return basis[:,:3,:3]@r.transpose(0,2,1)@delta@r
def aim(world,rest,source,position,cfg,preset,portrait):
    head=cfg['head'];eyes=cfg['eyes']
    H=world[:,head,:3,:3]@rest[head,:3,:3].T
    n=H@cfg['rig_front'];center=world[:,head,:3,3]
    def smooth(v):return blur(v,cfg['damping'],axis=0,mode='nearest')
    def follow(v):return unit(smooth(v))
    target=unit(position-center)
    swing=limit(smooth(towards(n,target))*preset['head_gain'],cfg['head_limit'][int(not portrait)])
    # Avoid erasing emphatic head tilt or snapping at a cut.
    Q=turn(swing);actual=apply(Q,n)
    delta={head:Q}
    for j in eyes:
        pivot=center+apply(Q,world[:,j,:3,3]-center)
        direct=follow(position-pivot)
        f=apply(Q,world[:,j,:3,:3]@rest[j,:3,:3].T@cfg['rig_front'])
        # The authored iris lies well away from its pivot. Calibrate the visual lever.
        rot=turn(limit(smooth(towards(f,direct))*preset['eye_gain'],cfg['eye_limit']))
        delta[j]=Q.transpose(0,2,1)@rot@Q
    return delta
def project(x,cam):
    B=cam[3:12].reshape(3,3)
    u=(x-cam[:3])@B.T
    return np.c_[u[:,:2]*(-cam[12]/u[:,2,None])-cam[13:15],-u[:,2]]
def groups(g,cfg):
    parent=g['parent'];v,b,w=g['weights'].T
    def subtree(j):
        hit=np.zeros(len(parent),bool);hit[j]=True
        for _ in range(len(parent)):
            old=hit.copy();hit|=(parent>=0)&hit[parent]
            if np.array_equal(old,hit):break
        weights=np.bincount(v.astype(int),weights=hit[b.astype(int)]*w,minlength=len(g['base']))
        ids=np.where(weights>1.e-6)[0]
        return ids,weights[ids,None].astype('f')
    return {j:subtree(j)for j in [cfg['head'],*cfg['eyes'],*cfg['shoulders'],*cfg['wrists'],*cfg['elbows']]}
def approximate(x,world,changes,regions,cfg):
    a=x.copy()
    # Child first. Blended seam vertices are approximated only for the preview.
    for j in [*cfg['eyes'],cfg['head'],*cfg['elbows'],*cfg['shoulders']]:
        if j not in changes:continue
        ids,w=regions[j];center=world[j,:3,3]
        a[ids]+=w*((a[ids]-center)@(changes[j]-np.eye(3)).T)
    return a
class MeshCache:
    def __init__(self,folder):
        w=Path(folder);self.w=w
        self.mapping=json.loads((w/'timeline.json').read_text())['mapping']
        self.x=np.load(w/'A/mesh.npy','r')
        self.q=dict(np.load(w/'D.npz'))
    def __getitem__(self,i):
        u=self.mapping[i]
        if u!=int(u):return np.load(self.w/'handles'/f'{i+1}.npy')
        a=self.x[int(u)-1].copy()
        a[self.q['ids']]+=self.q['delta'][int(u)-1]
        return a
