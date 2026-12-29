"""Reduce the approved MG-B backplate to a low-bandwidth reflected color cue."""
from pathlib import Path
import sys
import numpy as np
from scipy.ndimage import gaussian_filter1d
from graphics import Graphics,cv
def bake(w,y):
    g=Graphics()
    q=np.loadtxt(w/'score.csv',delimiter=',')
    raw=[]
    for c in q:
        bg=g.render('B',c)
        # Upper and lower hemispheres. Smooth before sampling the world.
        small=(cv.resize(bg,(18,32),interpolation=cv.INTER_AREA)[:,:,::-1]/255.)**2.2
        raw.append([small[16:].mean((0,1)),small[:16].mean((0,1))])
    col=gaussian_filter1d(raw,2.2,axis=0,mode='wrap')
    np.savetxt(y/'reflection.csv',col.reshape(575,6),delimiter=',',fmt='%.7f')
if __name__=='__main__':bake(*map(Path,sys.argv[1:3]))
