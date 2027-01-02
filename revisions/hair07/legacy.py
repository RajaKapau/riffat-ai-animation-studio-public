"""Legacy benchmark uses the original Bullet bone pass plus R4 card compliance."""
import json
import sys
import time
from pathlib import Path
import numpy as np
from drive import benchmark,apply
ROOT=Path(__file__).resolve().parents[1]
for dep in ('ny67','r4','phy06'):
    sys.path.insert(0,str(ROOT/dep))
import pmx_physics as pmx
import locks


def old(root,assets,lib,model,hz,drive=None):
    start=time.process_time()
    p=json.loads((root/'profile.json').read_text())
    metadata=json.loads((assets/'rig.json').read_text())['bones']
    names=list(metadata)
    parents=[v['parent'] for v in metadata.values()]
    head=names.index(p['head'])
    children={head}
    for i,j in enumerate(parents):
        if j in children:
            children.add(i)
    perm=[0,2,1]
    scale=.08
    rest=np.array([v['pos'] for v in metadata.values()])
    H,D=drive if drive is not None else benchmark(30,np.array(p['pivot']))
    def convert(m):
        return m[:,:3,:3][:,perm][:,:,perm],apply(m,rest[:,perm]*scale)[:,:,perm]/scale
    r,x=convert(D)
    R,X=convert(H)
    rot=np.broadcast_to(r[:,None],(*x.shape,3)).copy()
    ids=sorted(children)
    x[:,ids]=X[:,ids]
    rot[:,ids]=R[:,None]
    tables=pmx.read_tail(model,p['pmx_offset'])
    a,b,_=pmx.simulate(tables,x,rot,rest,library=lib,substeps=hz//30,settle=hz,
                       meters_per_unit=scale)
    a,b=pmx.follow_tips((x,rot),(a,b),parents,tables[0][:,0].astype(int))
    # Inverse head frame. Never apply these bone deltas again at bake time.
    L=R.swapaxes(1,2)
    b=L[:,None]@b
    a=(a-X[:,head,None])@R+rest[head]
    g=np.load(assets/'geo.npz')
    labels=np.load(root/'attrs.npz')['region']
    hair=np.flatnonzero(labels>=0)
    labels=labels[hair]
    bind=np.load(root/'B-geom.npz')['x'][hair][:,perm]/scale
    bone,w=g['b'][hair],g['w'][hair]
    local=np.zeros((len(H),len(hair),3))
    for j in range(w.shape[1]):
        mask=w[:,j]>0
        idx=bone[mask,j]
        local[:,mask]+=w[None,mask,j,None]*(a[:,idx]+np.einsum('fnij,nj->fni',b[:,idx],bind[mask]-rest[idx]))
    cfg=json.loads((root/'legacy.json').read_text())['settings']
    out=np.zeros_like(local)
    for group,cards in p['regions'].items():
        if group in ('scalp','braid'):
            continue
        for label in cards:
            m=labels==label
            name={'fringe':'bangs','temple':'side','frame':'side','side':'side'}.get(group,'rear')
            if group=='wisp' and bind[m,1].mean()>rest[head,1]:
                name='tuft'
            key='side_L' if bind[m,0].mean()>0 else 'side_R'
            base,tip,*ref=cfg[key if name=='side' else name]
            z,_=locks.solve(name,local[:,m],bind[m],labels[m],X[:,head],R,rest[head],
                            base,tip,ref,30,scale*1000)
            out[:,m]=z-z[0]
    print('legacy',hz,np.max(np.linalg.norm(out,axis=2))*scale,time.process_time()-start,flush=True)
    return (out[:,:,perm]*scale).astype('f')


if __name__=='__main__':
    root,assets,lib,model=map(Path,sys.argv[1:])
    for hz in (120,60,120):
        data=old(root,assets,lib,model,hz)
        path=root/f'A{hz}.npy'
        if path.exists():
            np.testing.assert_array_equal(data,np.load(path))
        else:
            np.save(path,data)
