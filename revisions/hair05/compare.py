"""Frozen non-hair alignment. Compare only the trusted part of each image."""
import json
import sys
import time
from pathlib import Path
import numpy as np
import cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair04'))
from alignment import project, raster, align


def read(path):
    return json.loads(path.read_text())


def measure(a,b,valid):
    a,b=[np.uint8(mask&valid) for mask in (a,b)]
    kernel=np.ones((3,3),np.uint8)
    inside=cv2.erode(np.uint8(valid),kernel)
    x,y=[(m-cv2.erode(m,kernel))&inside for m in (a,b)]
    def dist(p,q):
        return cv2.distanceTransform(1-p,cv2.DIST_L2,5)[q>0]
    error=np.r_[dist(x,y),dist(y,x)] if x.any() and y.any() else []
    return dict(iou=float((a&b).sum()/max(1,(a|b).sum())),
                contour_px=float(np.mean(error)) if len(error) else None)


def calibrate(root):
    cfg=read(root/'mapping.json')
    mesh=np.load(root/'mesh.npz')
    fits=[]
    for v in cfg['views']:
        w,h=v['viewport']
        im=cv2.imread(str(root/v['image']),0)
        if im is None:
            raise ValueError('missing reference image')
        fits.append(align(mesh['x'],mesh['faces'],mesh['slots'],cfg,v,im[:h,:w]))
    (root/'fit.json').write_text(json.dumps(fits,indent=2))


def run(root,k):
    start=time.process_time()
    d=read(root/'blueprint.json')
    cfg=read(root/'mapping.json')
    fits=read(root/'fit.json')
    data=np.load(root/(k+'-geom.npz'))
    x,f,s=data['x'].astype(float),data['f'],data['s']
    use=~np.isin(s,cfg['exclude'])
    s,f=s[use],f[use]
    x[np.setdiff1d(np.arange(len(x)),f.ravel())]=cfg['pivot']
    results=[]
    assert len(fits)==len(cfg['views'])
    for i,(v,fit) in enumerate(zip(cfg['views'],fits)):
        p=project(x,fit['camera'],cfg,v)
        visible=raster(p,f,s,v['viewport'])
        ref,valid=[cv2.imread(str(root/v[n]),0)>127 for n in ['mask','valid']]
        hair=np.isin(visible,cfg['slots'])
        scores=measure(ref,hair,valid)
        eyes=np.isin(visible,cfg['eyes'])
        results.append(dict(view=i,review=i in d['review_views'],eyes_px=int(eyes.sum()),**scores))
        if i==cfg.get('front_index',0):
            row,col=np.nonzero(eyes)
            if len(col):
                box=np.s_[max(0,row.min()-115):row.max()+110,max(0,col.min()-74):col.max()+75]
                results[-1]['fringe']=measure(ref[box],hair[box],valid[box])
        print(k,i,scores,flush=True)
    # Fixed 8 mm surface cells, sampled at triangle centroids and corners.
    tri=x[f[np.isin(s,cfg['slots'])]]
    cells=np.unique(np.floor(np.vstack((tri.reshape(-1,3),tri.mean(1)))/.008),axis=0)
    bins=(cells[:,2]*.008-cfg['pivot'][2])/cfg['unit']
    out=dict(views=results,surface_cells=np.histogram(bins,[-np.inf,-4,-1,0,np.inf])[0].tolist(),
             cpu=time.process_time()-start)
    (root/(k+'-views.json')).write_text(json.dumps(out,indent=2))


if __name__=='__main__':
    cv2.setNumThreads(1)
    path=Path(sys.argv[1])
    for key in sys.argv[2:]:
        if key=='align':
            calibrate(path)
        else:
            run(path,key)
