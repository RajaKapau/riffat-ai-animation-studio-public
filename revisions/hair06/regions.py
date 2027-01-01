"""Use a frozen calibration to partition observations, never to bake screenshot RGB."""
import json
import sys
from pathlib import Path
import numpy as np
import cv2

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'hair04'))
from alignment import raster,project


def read(p):
    return json.loads(Path(p).read_text())


def stats(rgb):
    lab=cv2.cvtColor(rgb.astype('f').reshape(-1,1,3)/255,cv2.COLOR_RGB2LAB)[:,0]
    return dict(n=len(rgb),lab=np.percentile(lab,[10,50,90],axis=0).tolist(),
                rgb=np.median(rgb,axis=0).tolist())


def extract(root):
    profile=read(root/'profile.json')
    geo=np.load(root/'B-geom.npz')
    attrs=np.load(root/'attrs.npz')
    cfg=read(root/'mapping.json')
    cameras=read(root/'fit.json')
    x,f,s=geo['x'],geo['f'],geo['s']
    ids=attrs['region']
    label=np.zeros(len(s),np.int32)
    for j,(name,groups) in enumerate(profile['regions'].items(),1):
        label[np.isin(ids[f[:,0]],groups)]=j
    label[(label==profile['tail_id'])&(attrs['root_tip'][f].mean(1)>.78)]=len(profile['regions'])+1
    assert (label[np.isin(s,cfg['slots'])]>0).all()
    use=~np.isin(s,cfg['exclude'])
    f,label=f[use],label[use]
    x[np.setdiff1d(np.arange(len(x)),f.ravel())]=cfg['pivot']
    results=[]
    for i,(v,fit) in enumerate(zip(cfg['views'],cameras,strict=True)):
        p=project(x,fit['camera'],cfg,v)
        w,h=v['viewport']
        img=cv2.imread(str(root/v['image']))[:h,:w,::-1]
        valid=cv2.imread(str(root/v['valid']),0)>127
        ref=cv2.imread(str(root/v['mask']),0)>127
        y0,x0,w0,h0=cv2.boundingRect(np.uint8(valid&ref))
        lo=p[f,:2].min(1)
        hi=p[f,:2].max(1)
        cut=(lo[:,0]<=y0+w0+20)&(lo[:,1]<=x0+h0+20)&(hi[:,0]>=y0-20)&(hi[:,1]>=x0-20)
        mask=raster(p,f[cut],label[cut],(w,h)).clip(min=0).astype('uint8')
        cv2.imwrite(str(root/f'zone{i}.png'),mask)
        inside=cv2.erode((valid&ref).astype('uint8'),np.ones((5,5),'uint8'))>0
        data={}
        for j,n in enumerate([*profile['regions'],'tips'],1):
            m=inside&(mask==j)
            if m.sum()>=32:
                data[n]=stats(img[m])
        results.append(dict(index=i,regions=data,uncertainty=fit['uncertainty_px']))
        print(i,len(data),flush=True)
    (root/'observed.json').write_text(json.dumps(results,indent=2))


if __name__=='__main__':
    cv2.setNumThreads(1)
    extract(Path(sys.argv[1]))
