"""Apply approved E1 shadow and MG-B under a straight-alpha RGBA plate at any 9:16 resolution."""
from pathlib import Path
import sys
import numpy as np
import cv2 as cv
from graphics import Graphics

def merge(bg,rgb,a):
    h,w=a.shape[:2]
    if w*16!=h*9:raise ValueError('Use 9:16 images')
    mask=np.clip(np.rint(255*a),0,255).astype('u1')
    alpha=cv.resize(mask,(135,240),interpolation=cv.INTER_AREA)
    sh=cv.warpAffine(cv.GaussianBlur(alpha,(17,17),3.6),np.float32([[4,0,8],[0,4,14]]),(540,960))
    shaded=cv.subtract(bg,cv.merge([sh//22,sh//10,sh//12]))
    back=cv.resize(shaded,(w,h),interpolation=cv.INTER_CUBIC)
    return np.clip(np.rint(255*rgb[:,:,::-1]*a+back*(1-a)),0,255).astype('u1')

if __name__=='__main__':
    filename,num,target=sys.argv[1:]
    index=int(num)-1
    if not 0<=index<575 or Path(target).exists():raise ValueError('Check frame or destination')
    q=np.loadtxt(Path(__file__).with_name('score.csv'),delimiter=',')
    src=cv.imread(filename,cv.IMREAD_UNCHANGED)
    if src.shape[-1]!=4 or src.dtype not in [np.uint16,np.uint8]:raise ValueError('Use RGBA PNG')
    x=src.astype(float)/np.iinfo(src.dtype).max
    assert cv.imwrite(target,merge(Graphics().render('B',q[index]),x[:,:,2::-1],x[:,:,3:]))
