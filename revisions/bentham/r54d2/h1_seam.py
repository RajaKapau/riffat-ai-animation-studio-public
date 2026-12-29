"""D2 jacket fold protection. Optional right sleeve corrective for H1 clearance."""
from pathlib import Path
import sys
import numpy as np


def fit(w):
    from scipy.sparse import csr_matrix
    from direction import config, groups, unit
    from h1 import rotation
    g = dict(np.load(w/'geometry.npz'))
    r = g['rest']
    p = np.load(w/'A-native.npz')['pose']
    run = np.load(w/'h1-rotation.npz')
    f,Q = rotation(p,229,run['angles'][1])
    Y = np.load(w/'h1-world.npy','r')
    s = groups(g,config())[227][0]
    h = (g['base'][s]-r[227,:3,3])@unit(r[229,:3,3]-r[227,:3,3])
    ix = s[h<.13]
    v,b,a = g['weights'].T
    B = csr_matrix((a,(v,b)),shape=(len(g['base']),len(r)))
    M = p[f]@np.linalg.inv(r)
    descendants = np.zeros(len(r),bool)
    descendants[227] = True
    for _ in range(32):
        descendants |= descendants[g['parent']] & (g['parent']>=0)
    M[:,descendants,:3,:3] = Q[:,None]@M[:,descendants,:3,:3]
    linear = M[:,:,:3,:3].transpose(1,0,2,3).reshape(len(r),-1)
    R = (B[ix]@linear).reshape(len(ix),len(f),3,3).transpose(1,0,2,3)
    perm = np.zeros(len(g['base']),int)
    perm[run['ids']] = np.arange(len(run['ids']))
    delta = Y[f[:,None],perm[ix]]
    # Preserve the source fold through 5 mm distal to the elbow.
    fade = np.clip((h[h<.13]-.005)/.125,0,1)
    wanted = (fade-1)[None,:,None]*delta
    z = np.linalg.solve(R,wanted[:,:,:,None])[:,:,:,0]
    u,sig,vt = np.linalg.svd(z.reshape(len(f),-1),full_matrices=False)
    rank = 8
    a = u[:,:rank]*sig[:rank]
    scale = abs(a).max(0)*1.001
    weights = np.zeros((len(p),rank),'f')
    weights[f] = a/scale
    basis = (vt[:rank]*scale[:,None]).reshape(rank,-1,3).astype('f')
    local = (weights[f]@basis.reshape(rank,-1)).reshape(z.shape)
    world = np.einsum('...ij,...j->...i',R,local)
    np.savez(w/'h1-seam.npz',ids=ix,basis=basis,weights=weights,world=world.astype('f'),f=f)


def apply_seam(X,w):
    z = np.load(Path(w)/'h1-seam.npz')
    X[z['f'][:,None],z['ids']] += z['world']
    return X


def seam(mesh,xyz,w,setcurve):
    """Run after creating A–D surface actions. Mute 'D2 Seam' keys for H1 original."""
    import bpy
    z = np.load(Path(w)/'h1-seam.npz')
    for j,mode in enumerate(z['basis']):
        key = mesh.shape_key_add(name=f'D2 Seam {j+1}',from_mix=False)
        out = xyz.copy()
        out[z['ids']] += mode@np.linalg.inv(np.array(mesh.matrix_world)[:3,:3]).T
        key.data.foreach_set('co',out.ravel())
        key.slider_min = -1
        key.slider_max = 1
        for tag in 'ABCD':
            action = bpy.data.actions['D2 • '+tag+' Surface']
            setcurve(action,key.path_from_id('value'),0,z['weights'][:,j])


if __name__=='__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r54c1'))
    fit(Path(sys.argv[1]))
