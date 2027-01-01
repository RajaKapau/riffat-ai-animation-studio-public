"""Fixed ROI and area-stratified occupancy. Complements topology-sensitive pair counts."""
import sys
from pathlib import Path
import json
import cv2
import numpy as np
from compare import project, raster, measure, read


def regional(root,k):
    cfg=read(root/'mapping.json')
    fits=read(root/'fit.json')
    d=np.load(root/(k+'-geom.npz'))
    x,f,s=d['x'],d['f'],d['s']
    use=np.isin(s,cfg['slots']+cfg['eyes']+cfg['face']+cfg['crown'])
    idx=cfg.get('front_index',0)
    view=cfg['views'][idx]
    cam=fits[idx]['camera']
    p=project(x,cam,cfg,view)
    eyes=np.unique(f[np.isin(s,cfg['eyes'])])
    left,top=np.floor(p[eyes,:2].min(0)).astype(int)
    right,bottom=np.ceil(p[eyes,:2].max(0)).astype(int)
    span=right-left
    if span<=0:
        raise ValueError('eye markers required for frontal crop')
    w,h=view['viewport']
    x0=max(0,left-span//2)
    x1=min(w,right+span//2)
    y0=max(0,top-span)
    y1=min(h,bottom+span)
    box=np.s_[y0:y1,x0:x1]
    p[:,:2]-=[x0,y0]
    area=(x1-x0,y1-y0)
    filt=use&np.all(p[f,:2].max(1)>=0,axis=1)&np.all(p[f,:2].min(1)<area,axis=1)
    mask=raster(p,f[filt],s[filt],area)
    ref,valid=[cv2.imread(str(root/view[name]),0)[box]>127 for name in ('mask','valid')]
    hair=np.isin(mask,cfg['slots'])
    visible=np.isin(mask,cfg['eyes'])
    mid=(right+left)//2-x0
    region=measure(ref,hair,valid)
    # Keep the same number of surface samples even when tessellation changes.
    tri=x[f[np.isin(s,cfg['slots'])]].astype(float)
    a,b,c=tri.transpose(1,0,2)
    ar=.5*np.linalg.norm(np.cross(b-a,c-a),axis=1)
    rng=np.random.default_rng(71)
    sel=rng.choice(len(ar),200000,p=ar/ar.sum())
    uv=rng.random((len(sel),2))
    uv[uv.sum(1)>1]=1-uv[uv.sum(1)>1]
    xyz=a[sel]+(b[sel]-a[sel])*uv[:,0:1]+(c[sel]-a[sel])*uv[:,1:]
    xyz=(xyz-cfg['pivot'])/cfg['unit']
    bins=np.array([-np.inf,-4,-1,0,np.inf])
    ranges=[]
    for lo,hi in zip(bins,bins[1:]):
        points=xyz[(xyz[:,2]>=lo)&(xyz[:,2]<hi)]
        if not len(points):
            ranges.append(None)
            continue
        size=np.ptp(np.percentile(points,[2,98],axis=0),axis=0)
        ranges.append(dict(area_share=len(points)/len(xyz),extent_mm=(1000*cfg['unit']*size).tolist(),
                           cells=len(np.unique(np.floor(points*10),axis=0))))
    results=dict(front_box=list(map(int,[x0,y0,x1,y1])),region=region,eyes_left_right_px=[
        int(visible[:,:mid].sum()),int(visible[:,mid:].sum())],area_m2=float(ar.sum()),zones=ranges)
    (root/(k+'-regional.json')).write_text(json.dumps(results,indent=2))


if __name__=='__main__':
    for k in sys.argv[2:]:
        regional(Path(sys.argv[1]),k)
