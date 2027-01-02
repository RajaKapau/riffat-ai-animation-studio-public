"""Material-ID reprojection using only private, locked geometry and reference cameras."""
from pathlib import Path
import sys
import cv2
import numpy as np
from recover import read,write
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair04'))
from alignment import project,raster

def sample(img,shot,mask=False):
    _,(x,y,width),w,h,_=shot
    scale=width/w
    t=np.float32([[scale,0,x-width/2+(scale-1)/2],[0,scale,y-h*scale/2+(scale-1)/2]])
    return cv2.warpAffine(img,t,(w,h),flags=cv2.WARP_INVERSE_MAP |
                          (cv2.INTER_NEAREST if mask else cv2.INTER_LINEAR),borderValue=0)


def inside(mask,label,margin):
    return cv2.erode(np.uint8(mask==label),np.ones((2*margin+1,)*2,'uint8'))>0


def summary(rgb):
    lab=cv2.cvtColor(rgb.astype('f').reshape(-1,1,3)/255,cv2.COLOR_RGB2LAB)[:,0]
    return dict(n=len(rgb),rgb=np.median(rgb,0).tolist(),lab=np.percentile(lab,[10,50,90],axis=0).tolist())


def extract(root):
    geo=np.load(root/'B-geom.npz')
    cfg=read(root/'mapping.json')
    use=~np.isin(geo['s'],cfg['exclude'])
    f,slots=geo['f'][use],geo['s'][use]
    x=geo['x']
    x[np.setdiff1d(np.arange(len(x)),f.ravel())]=cfg['pivot']
    rows=[]
    for i,(view,fit) in enumerate(zip(cfg['views'],read(root/'fit.json'),strict=True)):
        p=project(x,fit['camera'],cfg,view)
        w,h=view['viewport']
        img=cv2.imread(str(root/view['image']))[:h,:w,::-1]
        mask=(raster(p,f,slots,(w,h))+1).astype('uint8')
        margin=max(2,min(8,round(fit['uncertainty_px'])))
        stats={}
        for slot in np.unique(slots):
            pixels=img[inside(mask,slot+1,margin)]
            if len(pixels)>=48:
                stats[str(slot)]=summary(pixels)
        cv2.imwrite(str(root/f'id{i}.png'),mask)
        rows.append(dict(index=i,uncertainty=fit['uncertainty_px'],margin=margin,slots=stats))
    write(root/'observed.json',rows)


if __name__=='__main__':
    cv2.setNumThreads(1)
    extract(Path(sys.argv[1]))
