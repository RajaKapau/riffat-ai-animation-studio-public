"""Bentham H1 clearance trial. Run with R5.4C.1 modules on PYTHONPATH."""
from pathlib import Path
import sys
import numpy as np


def rotation(p, j, degree):
    """Bound the swing to the passive hold and ease through direction changes."""
    from direction import unit, turn
    frames = np.arange(1, len(p)+1)
    intervals = [(204, 215, 310, 320), (458, 469, 575, 590)] if j == 229 else [(0, 1, 53, 62)]
    amount = np.zeros(len(p))
    for a, b, c, d in intervals:
        u = np.minimum((frames-a)/(b-a), (d-frames)/(d-c)).clip(0,1)
        amount += u*u*(3-2*u)
    f = np.flatnonzero(amount)
    shoulder, elbow, wrist = p[f,j-4,:3,3], p[f,j-2,:3,3], p[f,j,:3,3]
    side = shoulder-p[f,225 if j==166 else 162,:3,3]
    back = unit(np.cross(side,[0,0,1]))*(-1 if j==166 else 1)
    axis = unit(np.cross(wrist-elbow,back))
    return f, turn(axis*np.deg2rad(amount[f,None]*degree))


def fit(w, angles=(4.,12.)):
    from scipy.sparse import csr_matrix
    from direction import config, groups
    g = dict(np.load(w/'geometry.npz'))
    p = np.load(w/'A-native.npz')['pose']
    G = groups(g,config())
    ids = np.concatenate([G[j][0] for j in config()['elbows']])
    world = np.zeros((len(p),len(ids),3),'f')
    v,b,a = g['weights'].T
    B = csr_matrix((a,(v,b)),shape=(len(g['base']),len(g['rest'])))
    M = p@np.linalg.inv(g['rest'])
    extra = np.tile(np.eye(3),(2,len(p),1,1))
    start = 0
    for k,(j,degree) in enumerate(zip(config()['wrists'],angles)):
        f,Q = rotation(p,j,degree)
        E = p[f,j-2,:3,:3].astype(float)
        extra[k,f] = np.linalg.inv(E)@Q@E
        ix, strength = G[j-2]
        rest = np.c_[g['base'][ix],np.ones(len(ix))]
        desc = np.zeros(len(g['rest']),bool)
        desc[j-2] = True
        for _ in range(32):
            desc |= desc[g['parent']] & (g['parent']>=0)
        # Rotate only the descendants' contribution to each blended seam.
        L = B[ix][:,desc]
        for t,R in zip(f,Q):
            aff = (L@M[t,desc,:3].reshape(desc.sum(),12)).reshape(-1,3,4)
            weighted = np.einsum('ijk,ik->ij',aff,rest)
            arm = weighted-strength*p[t,j-2,:3,3]
            world[t,start:start+len(ix)] = arm@(R-np.eye(3)).T
        start += len(ix)
    print('peak mm',1000*np.linalg.norm(world,axis=-1).max(),flush=True)
    np.savez(w/'h1-rotation.npz',ids=ids,extra=extra,angles=angles)
    np.save(w/'h1-world.npy',world)


def apply_delta(X, w):
    ids = np.load(Path(w)/'h1-rotation.npz')['ids']
    delta = np.load(Path(w)/'h1-world.npy','r')
    assert delta.shape==(len(X),len(ids),3)
    for i in range(len(X)):
        X[i,ids] += delta[i]
    from h1_seam import apply_seam
    apply_seam(X,w)
    return X


def clearance(arm, original, w):
    """Return a separate action. Caller decides whether to activate it."""
    from mathutils import Quaternion, Matrix
    assert original.name == 'D1 • H1'
    original.use_fake_user = True
    act = original.copy()
    act.name = 'D2 • H1 Clearance'
    act.use_fake_user = True
    extra = np.load(Path(w)/'h1-rotation.npz')['extra']
    for name, transforms in zip(('左ひじ','右ひじ'),extra):
        bone = arm.pose.bones[name]
        path = bone.path_from_id('rotation_quaternion')
        curves = [act.fcurves.find(path,index=i) for i in range(4)]
        assert bone.rotation_mode == 'QUATERNION' and all(curves)
        for i,R in enumerate(transforms):
            if np.array_equal(R,np.eye(3)):
                continue
            q = Quaternion([c.evaluate(i+1) for c in curves])
            v = q @ Matrix(R).to_quaternion()
            if v.dot(q)<0:
                v.negate()
            for c,t in zip(curves,v):
                pt = c.keyframe_points[i]
                assert pt.co.x == i+1
                pt.co.y = t
        for c in curves:
            c.update()
    return act


if __name__ == '__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r54c1'))
    fit(Path(sys.argv[1]))
