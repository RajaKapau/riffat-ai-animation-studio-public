"""Frame-locked musical cues. No character variant is used to score the graphics."""
from pathlib import Path
import sys,json
import numpy as np
from scipy.ndimage import gaussian_filter1d

def score(beats,spans,cuts,motion):
    f=np.arange(1,576)
    t=(f-1)/575
    flux,bass=beats['flux'],beats['bass']
    energy=.30+.38*np.minimum(1,flux/np.percentile(flux,90))+.32*bass/bass.max()
    d=f[:,None]-beats['grid_frame']
    impulse=(np.exp(-.5*(d/np.where(d<0,1.4,3.1))**2)*energy).max(1)
    turn=np.zeros_like(t);wipe=np.zeros_like(t);side=np.ones_like(t)
    for j,(a,_,b,_) in enumerate(spans):
        k=(f>=a)&(f<=b)
        u=(f[k]-a)/(b-a)
        turn[k]=np.sin(np.pi*u)**2
        wipe[k]=u*u*(3-2*u)
        side[k]=(-1)**j
    shot=gaussian_filter1d((cuts!=cuts[0]).astype(float),3.,mode='wrap')
    momentum=gaussian_filter1d(motion[:,0],3,mode='wrap')
    pace=np.tanh(momentum/np.percentile(abs(momentum),85))
    # A periodic opening flourish also returns on the last beat.
    hook=np.exp(-.5*(np.minimum(t,1-t)*575/8)**2)
    fade=1-hook
    return np.column_stack((t,np.maximum(impulse*fade,.66*hook),turn,wipe,side,shot,pace*fade))

if __name__=='__main__':
    d,w=map(Path,sys.argv[1:3])
    o=w.parent/'R5.4D.4'
    beats=np.genfromtxt(Path(__file__).resolve().parent.parent/'r54d3/evidence/beats.csv',names=True,delimiter=',')
    q=score(beats,json.loads((o/'maps.json').read_text())['B'],np.load(d/'qc/projections.npz')['kind'],np.load(o/'forces.npz')['linear'])
    np.savetxt(w/'score.csv',q,fmt='%.8f',delimiter=',',header='cycle,beat,turn,wipe,side,shot,momentum')
