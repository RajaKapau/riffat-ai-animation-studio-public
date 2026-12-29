"""Vertical-only calibration on native Rotation B. Keep lateral, depth, F and inertia."""
from pathlib import Path
import sys
import numpy as np
from soft import skin_delta
from elastic import constrain
from fit_f import setup

def gain(u,level):
    if not 3<=level<=4:raise ValueError('calibrated range 3..4')
    x=u*(level-1)
    z=np.maximum(np.abs(x)-1,0)
    return np.sign(x)*(np.minimum(1,np.abs(x))+z/(1+(z/1.52)**4)**.25)

def solve(d,w):
    o=w.parent/'R5.4D.4'
    g,q,m,roi,ind,ref,t,edges,skin,prox=setup(d,o)
    driver=np.load(w/'lift.npy')
    fields=np.load(o/'directions.npz')['basis']
    v=np.load(w/'all-lift.npy')
    ids=np.union1d(q['ids'],np.flatnonzero(v[:,2]))
    anchor=np.searchsorted(ids,q['ids'])
    modes=np.zeros((3,len(ids),3))
    modes[0,:,2]=v[ids,2]
    modes[1:,anchor]=fields[-2:]
    data=dict(ids=ids,basis=modes)
    # Volume projection uses the original tissue shell. The complete authored
    # Lift support is needed for continuous falloff across costume and skin.
    pose=np.load(o/'pose.npy').astype(float)
    for family in 'GH':
        mesh=np.load(o/(family+'.npy'),'r')
        local=(mesh[:,roi]-m[:,None,:3,3])@m[:,:3,:3]
        for level in [3,3.5]:
            name=family+str(int(10*level))
            raw=gain(driver,level)-gain(driver,4)
            co=np.c_[raw,np.zeros((len(raw),2))]
            # The D4 shell is a subset of the Lift support. Use it only to
            # project volume. Check strain on the full support in check.py.
            c,y=constrain(local[:,ind],modes[:,anchor],co,skin,ind,local,edges,cap=100.)
            assert np.max(abs(c))<1
            data[name]=c
            disp=(c@modes.reshape(3,-1)).reshape(len(c),len(ids),3)
            change=skin_delta(disp,ids,g['weights'],pose,g['rest'])@m[:,:3,:3]
            np.save(w/(name+'-local.npy'),change)
            assert np.allclose(c[:,0],raw)
            print(name,abs(c[:,0]-raw).max(),(local[:,ind]+y)[:,q['outer']].mean(1).std(0)*1000,flush=True)
    np.savez_compressed(w/'bounce.npz',**data)

if __name__=='__main__':
    solve(*map(Path,sys.argv[1:3]))
