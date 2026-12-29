"""Freeze the approved MG-B plane once, without EGL on the render host."""
import sys,hashlib
from pathlib import Path
import numpy as np
import cv2 as cv
out,delta=map(Path,sys.argv[1:])
sys.path.insert(0,str(delta))
from graphics import Graphics
g=Graphics()
q=np.loadtxt(delta/'score.csv',delimiter=',')
assert q.shape==(575,7)
folder=out/'assets'/'MG-B'
folder.mkdir(parents=True,exist_ok=True)
for i,c in enumerate(q,1):
    p=folder/f'{i:04}.webp'
    a=g.render('B',c)
    if not p.exists():
        assert cv.imwrite(str(p),a,[cv.IMWRITE_WEBP_QUALITY,101])
    assert np.array_equal(cv.imread(str(p)),a)
    if i%100==0:print(i,flush=True)
