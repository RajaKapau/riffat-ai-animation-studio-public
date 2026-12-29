"""Restrict the fitted modes to the exposed shell, without editing C-bebas, UVs or weights."""
from pathlib import Path
import numpy as np,sys,json
from hair import smoothstep,profile,graph
def envelope(x,frames,c,mesh):
    # Restore internal supports to the control. Use surface distance across
    # coincident UV seams so a neighbouring lock in space stays independent.
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import dijkstra
    _,e,comp=mesh
    u,inv=np.unique(x,axis=0,return_inverse=True)
    inv=inv.ravel()
    a=np.unique(np.sort(inv[e],axis=1),axis=0)
    length=np.linalg.norm(u[a[:,0]]-u[a[:,1]],axis=1)
    net=csr_matrix((length,tuple(a.T)),shape=(len(u),len(u)))
    seeds=np.unique(inv[np.isin(comp,c['interior_islands'])])
    if not len(seeds):raise ValueError('missing interior seed set')
    r=dijkstra(net,directed=False,indices=seeds,min_only=True)[inv]
    weight=smoothstep(r/c['radius_mm'])
    weight*=smoothstep((c['root_z_mm']-x[:,2])/c['root_width_mm'])
    clock=np.arange(1,frames+1)
    factor=np.ones(frames)
    for a,b in c['turn']:
        dist=np.maximum(0,np.maximum(a-clock,clock-b))
        factor=np.minimum(factor,1-(1-c['floor'])*np.exp(-.5*(dist/c['spread'])**2))
    return weight.astype('f'),factor.astype('f')
if __name__=='__main__':
    w=Path(sys.argv[1])
    plan=dict(np.load(w/'plans/free.npz'))
    cfg=profile(Path(__file__).parent/'profiles/bentham.json')
    x=np.load(w/'geometry.npz')['base'][plan['ids']]*1000
    band,fade=envelope(x,plan['values'].shape[1],cfg['shell'],graph(dict(np.load(w/'geometry.npz')),plan['ids']))
    plan['basis']*=band[None,:,None]
    plan['values']*=fade[None,:,None]
    print('interior and root vertices isolated',sum(band==0))
    np.savez_compressed(w/'plans/hair.npz',**plan)
