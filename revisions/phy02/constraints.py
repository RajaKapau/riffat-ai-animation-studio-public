"""C projects the B prediction at each sample. No forces fed back."""
import ctypes as ct
import os
import numpy as np
from engine import CFG, Reduced, old


def distances(m, x, hz):
    lib = ct.CDLL(os.environ['PHY_LIB'])
    func = lib.project
    fp = np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
    ip = np.ctypeslib.ndpointer(dtype=np.int32,flags='C_CONTIGUOUS')
    func.argtypes = [fp,fp,ip,fp,ct.c_int,ct.c_int,ct.c_int,ct.c_double,ct.c_double,ct.c_int]
    func.restype = None
    lengths = np.linalg.norm(m.bind[m.edges[:,0]]-m.bind[m.edges[:,1]],axis=1)
    func(x,m.gate,m.edges.astype(np.int32),lengths,len(m.bind),len(lengths),len(x),
         1/hz,CFG['xpbd_stiffness_N_m'],CFG['sweeps'])


def contact(m, x):
    x[:,:,1] = np.maximum(x[:,:,1], m.floor)


def restore_volume(m, x):
    # Preserve contact via horizontal modes only. Fixed vertices remain fixed.
    rest = m.bind[None]
    target = old.ref._volumes(rest,m.centers,m.shells)
    modes = []
    for c, ids in zip(m.centers,m.ids):
        mode = np.zeros_like(rest)
        mode[0,ids] = (m.bind[ids]-c)*[1,0,1]*m.gate[ids,None]
        modes.append(np.broadcast_to(mode,x.shape))
    return old.ref._correct(rest,target,m.centers,m.shells,modes,x-rest)


class Projected:
    def solve(self, m, p, r, hz):
        x = np.ascontiguousarray(m.bind + Reduced().solve(m,p,r,hz))
        distances(m,x,hz)
        contact(m,x)
        return restore_volume(m,x)
