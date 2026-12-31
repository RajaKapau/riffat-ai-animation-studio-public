"""One-way deformation coupling. General remains a read-only field in carrier space."""
import numpy as np
from scipy.linalg import null_space
from fixture import p3, center, HERE, RATES
import json

SETTINGS = json.loads((HERE/"controls.json").read_text())


def basis(m,side,width=.019):
    """Orthonormal free graph coordinates, excluding net translation and fixed nodes."""
    ids = m.ids[side]
    points = m.bind[ids]
    free = m.gate[ids] > 0
    Q = np.zeros((len(ids),free.sum()-1))
    Q[free] = null_space(np.ones((1,free.sum())))
    # Smooth localization around the front, higher restoring stiffness at the back.
    radius = np.linalg.norm(points-m.bind[center(m,side)],axis=1)
    load = np.exp(-.5*(radius/width)**2)*m.gate[ids]
    edges = m.edges[np.isin(m.edges[:,0],ids)]-ids[0]
    i,j = edges.T
    w = (.02/np.linalg.norm(points[i]-points[j],axis=1))**2
    graph = np.zeros((len(ids),len(ids)))
    graph[i,j] = graph[j,i] = -w
    graph -= np.diag(graph.sum(1))
    stiffness = 90*graph+np.diag(265+900*(1-m.depth[ids])**2)
    eig,rot = np.linalg.eigh(Q.T@stiffness@Q)
    modes = Q@rot
    return modes,eig,modes.T@load


def integrate(eig,drive,hz,decay):
    """Modal solution of a spatially coupled membrane, piecewise linear forcing."""
    h = 1/hz
    alpha = decay+.003*(eig-eig.min())
    pole = -alpha + 1j*np.sqrt(eig-alpha**2)
    step = np.exp(pole*h)
    # Exact convolution against a linear segment.
    a = np.expm1(pole*h)/pole
    b = (a/h-1)/pole
    state = np.zeros((len(eig),3),complex)
    out = np.zeros((len(drive),len(eig),3))
    for f in range(1,len(drive)):
        state = step[:,None]*state+(a-b)[:,None]*drive[f-1]+b[:,None]*drive[f]
        out[f] = state.imag/pole.imag[:,None]
    return out


def membrane(m,g,hz,decay,width):
    out = np.zeros_like(g)
    for s,ids in enumerate(m.ids):
        modes,eig,force = basis(m,s,width)
        # Relative flex of the front patch against the middle ring. Rigid offset cancels.
        c = center(m,s)
        drive = g[:,c]-g[:,ids[m.depth[ids]==.5]].mean(1)
        q = integrate(eig,drive,hz,decay)
        out[:,ids] = (modes*(force*400))@q
    return out


def constrain(m,g,free):
    """Balance unilateral floor projection and preserve volume in horizontal modes."""
    x = m.bind+g
    residual = free.copy()
    modes = []
    for s,ids in enumerate(m.ids):
        mask = m.gate[ids]
        y = residual[:,ids,1]
        lower = m.floor-x[:,ids,1]

        for _ in range(len(ids)):
            y = np.maximum(y,lower)
            excess = y.sum(1)
            if abs(excess).max()<1e-12:
                break
            slack = (y>lower)*mask
            if np.any(slack.sum(1)==0):
                raise ValueError("infeasible contact")
            y -= excess[:,None]*slack/slack.sum(1,keepdims=True)
        else:
            raise ValueError('contact redistribution failed')
        residual[:,ids,1] = y
        mode = np.zeros_like(m.bind)
        vec = m.bind[ids]-m.centers[s]
        mode[ids] = (vec-np.average(vec,axis=0,weights=mask))*[1,0,1]*mask[:,None]
        modes.append(np.broadcast_to(mode,g.shape))
    ref = p3.prev.old.ref
    target = ref._volumes(m.bind[None],m.centers,m.shells)
    return ref._correct(x,target,m.centers,m.shells,modes,residual)


def peak(d):
    return float(np.linalg.norm(d,axis=-1).max())


def dual(m,g,hz,settings=SETTINGS):
    """Offline normalization per block. Return residual after projection, never mutate G."""
    if (hz not in RATES or g.ndim!=3 or not len(g) or g.shape[1:]!=m.bind.shape
            or not np.isfinite(g).all() or not np.issubdtype(g.dtype,np.floating)):
        raise ValueError('invalid general field')
    if set(settings)!=set(SETTINGS) or settings['internal_spread']!='Medium':
        raise ValueError('unsupported controls or spread')
    strength = settings['internal_intensity']
    persistence = settings['internal_persistence']
    if (not np.isfinite([strength,persistence]).all() or not 0<=strength<=2
            or not 1<=persistence<=3):
        raise ValueError('outside experimental domain')
    if strength==0:
        return np.zeros_like(g),[0.,0.]
    raw = membrane(m,g,hz,1.83/persistence,.019)
    gains = []
    for s,ids in enumerate(m.ids):
        c = center(m,s)
        response = peak(raw[:,c])
        gain = strength*peak(g[:,c])/response if response>1e-9 else 0.
        raw[:,ids] *= gain
        gains.append(gain)
    if not any(gains):
        return np.zeros_like(g),gains
    residual = constrain(m,g,raw)
    return residual,gains
