"""Experimental carrier-space backend. Only neutral PHY-02 fixtures."""
from pathlib import Path
import sys
import json
import numpy as np
from scipy.spatial.distance import cdist

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'phy02'))
import engine as prev
from constraints import contact, distances, restore_volume
from bench import metrics, strain
from phase import estimate

ARCHIVE = json.loads((HERE.parents[1]/'validation/phy02.json').read_text())
CASES = prev.CFG['cases']


def motion(case,hz):
    p,q,win = prev.poses(case,hz)
    return *prev.extract(p,q,hz),win


def controls(p,r,hz,softness,damping):
    from natupy import SwayModel
    signal = prev.drive(p,r,hz)
    rest, values = [], []
    for side in ('L','R'):
        sim = SwayModel(400,'none',adult=True,side=side,softness=softness,damping=damping)
        keys = list(sim.rest)
        rest.append(np.array([sim.rest[k] for k in keys])@prev.BASIS)
        samples = []
        for row in signal:
            a = sim.step(1/hz,row)
            samples.append([a[k] for k in keys])
        values.append(np.array(samples)@prev.BASIS)
    return np.array(rest), np.array(values)


def weights(x,c,kind):
    if kind == 'gaussian':
        return prev.weights(x,c)
    if kind not in ('compact','depth'):
        raise ValueError(kind)
    # Wendland C2 kernel. Increase separation across depth, compress along surface.
    scale = [0.93,0.93,1.55] if kind=='depth' else [1.,1.,1.]
    u = cdist(x*scale,c*scale)/.085
    w = np.maximum(1-u,0)**4*(1+4*u)
    if np.any(w.sum(1)<1e-10):
        raise ValueError('unsupported point outside kernel')
    return w/w.sum(1,keepdims=True)


def transfer(m,rest,values,kind):
    field = np.zeros((values.shape[1],*m.bind.shape))
    for ids,c,q in zip(m.ids,rest,values):
        field[:,ids] = weights(m.bind[ids],c,kind)@q
    gain = m.gate if kind!='depth' else m.gate*(.45+.55*m.depth)
    return gain[None,:,None]*field


def project(m,field,hz):
    x = np.ascontiguousarray(m.bind+field)
    distances(m,x,hz)
    contact(m,x)
    return restore_volume(m,x)


def measure(m,d,p,r,hz,win,case):
    if not np.isfinite(d).all():
        raise ValueError('divergent state')
    row = metrics(m,d[win],p[win],r[win],hz,case)
    row.update(case=case,hz=hz)
    if case=='loop':
        row['loop_2hz'] = estimate(prev.bake(d,hz,win),m)
        row['cycle_mismatch_mm'] = 1000*np.linalg.norm(d[win.stop]-d[win.start],axis=1).max()
    return row


def dump(path,result):
    Path(path).write_text(json.dumps(result,indent=2,default=lambda x:x.tolist(),allow_nan=False)+'\n')


def archived(case,hz):
    return next(x.copy() for x in ARCHIVE if x['backend']=='C' and x['case']==case and x['hz']==hz)

CONFIG = json.loads((HERE/'settings.json').read_text())


def load_field(root,case,hz,m):
    with np.load(root/f'{case}-{hz}.npz') as data:
        return transfer(m,data['rest'],data['values'],'compact')


class EdgeProjector:
    """Reuse PHY-02's ABI, with effective inverse masses and physical compliance."""
    def __init__(self,m,inv_mass,hz,cfg):
        import ctypes as ct
        import os
        self.fn = ct.CDLL(os.environ['PHY_LIB']).project
        fp = np.ctypeslib.ndpointer(dtype=np.float64,flags='C_CONTIGUOUS')
        ip = np.ctypeslib.ndpointer(dtype=np.int32,flags='C_CONTIGUOUS')
        self.fn.argtypes = [fp,fp,ip,fp,ct.c_int,ct.c_int,ct.c_int,ct.c_double,ct.c_double,ct.c_int]
        self.fn.restype = None
        i,j = m.edges.T
        lengths = np.linalg.norm(m.bind[i]-m.bind[j],axis=1)
        self.args = (inv_mass,m.edges.astype(np.int32),lengths,len(m.bind),len(i),1,
                     1/hz,1/cfg['edge_compliance_m_N'],cfg['sweeps'])

    def __call__(self,x):
        self.fn(x,*self.args)


class Coupled:
    """Implicit viscoelastic graph tracking a single moving rest field in carrier space."""
    def __init__(self,cfg=CONFIG):
        if cfg['volume_ml']!=400 or cfg['condition']!='none':
            raise ValueError('only the 400 mL neutral calibration is supported')
        self.cfg = cfg

    def solve(self,m,p,r,hz):
        data = controls(p,r,hz,self.cfg['softness'],self.cfg['damping'])
        return self.integrate(m,transfer(m,*data,'compact'),hz)

    def integrate(self,m,target,hz,*,xpbd=True,volume=True):
        c = self.cfg
        h = 1/hz
        if (hz not in (60,120) or target.shape[1:]!=m.bind.shape or not len(target)
                or not np.isfinite(target).all()):
            raise ValueError('unsupported clock or field')
        if any(not np.isfinite(c[k]) or c[k]<=0 for k in (
                'depth_power','base_mass_kg','front_mass_ratio','target_compliance_m_N','front_compliance_ratio',
                'damping_ratio','shear_N_m','edge_compliance_m_N','sweeps')):
            raise ValueError('invalid material')
        mass = c['base_mass_kg']*(1+(c['front_mass_ratio']-1)*m.depth)
        compliance = c['target_compliance_m_N']*(1+(c['front_compliance_ratio']-1)*m.depth**c['depth_power'])
        k = 1/compliance
        drag = 2*c['damping_ratio']*np.sqrt(mass*k)
        # Backward Euler for M u'' + D u' + K(u-target) + shear L u = 0.
        i,j = m.edges.T
        graph = np.zeros((len(k),len(k)))
        graph[i,j] = graph[j,i] = -c['shear_N_m']
        system = graph+np.diag(mass+h*drag+h*h*k)/(h*h)-np.diag(graph.sum(1))
        mobile = m.gate>0
        live = np.ix_(mobile,mobile)
        inverse = np.zeros_like(system)
        inverse[live] = np.linalg.inv(system[live])
        if xpbd:
            edges = EdgeProjector(m,mobile/(h*h*system.diagonal()),hz,c)
        u,v = np.zeros_like(m.bind),np.zeros_like(m.bind)
        out = np.empty_like(target,dtype=float)
        for f,goal in enumerate(target):
            rhs = (mass/h**2+drag/h)[:,None]*u+(mass/h)[:,None]*v+k[:,None]*goal
            x = m.bind+inverse@rhs
            if xpbd:
                edges(x)
            contact(m,x[None])
            corrected = restore_volume(m,x[None])[0] if volume else x-m.bind
            v = (corrected-u)/h
            u = out[f] = corrected
        return out
