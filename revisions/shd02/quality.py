"""Measure display-referred proxies, with comparable eroded support for all candidates."""
from pathlib import Path
import sys
import cv2
import numpy as np
from recover import read,write
from regions import sample,inside

KEYS='ABC'
VIEWS=['front','left','right','back']


def lab(rgb):
    return cv2.cvtColor(np.float32(rgb)/255,cv2.COLOR_RGB2LAB)


def distance(a,b):
    return float(np.linalg.norm(np.subtract(a,b)))


def inputs(root,shot):
    j=shot[0]
    ids=sample(cv2.imread(str(root/f'id{j}.png'),0),shot,True).astype('i')-1
    ref=sample(cv2.imread(str(root/f'ref{j}.png')),shot)[:,:,::-1]
    return ids,ref


def stats(rgb,mask):
    data=lab(rgb)
    l=data[:,:,0]
    p=l[mask]
    hi=l-cv2.GaussianBlur(l,(0,0),1.35)
    return dict(n=len(p),lab=np.median(data[mask],0).tolist(),
                rgb=np.median(rgb[mask],0).tolist(),lightness=np.percentile(p,[5,50,95]).tolist(),
                clipped_pct=float(100*np.mean(rgb[mask].max(1)>=254)),
                black_pct=float(100*np.mean(p<5)),detail=float(np.mean(abs(hi[mask]))))


def evaluate(root):
    cv2.setNumThreads(1)
    cfg=read(root/'shots.json')
    obs=read(root/'observed.json')
    assert len(obs)==17
    regions_cfg=read(root/'profile.json')['regions']
    data={}
    for name,shot in cfg.items():
        images={}
        for k in KEYS:
            img=cv2.imread(str(root/k/(name+'.png')),-1)
            assert img.shape==(shot[3],shot[2],4) and img[:,:,3].max()==255
            assert read(root/k/(name+'.json'))['spp']==shot[-1]
            images[k]=img
        opaque=np.minimum.reduce([img[:,:,3] for img in images.values()])>245
        images={k:img[:,:,2::-1] for k,img in images.items()}
        mask=inside(opaque,1,2)
        row={'frame':{k:stats(img,mask) for k,img in images.items()}}
        data[name]=row
        if shot[0]<0:
            continue
        ids,ref=inputs(root,shot)
        if name!='neutral':
            images['Ref']=ref
        margin=max(2,round(obs[shot[0]]['margin']*shot[2]/shot[1][2]))
        regions={}
        labs={k:lab(v) for k,v in images.items()}
        details={k:np.abs(a[:,:,0]-cv2.GaussianBlur(a[:,:,0],(0,0),1.35)) for k,a in labs.items()}
        for r,slots in regions_cfg.items():
            region=inside(np.isin(ids,slots),1,margin)&opaque
            y,x=np.where(region)
            if len(x)<96:
                continue
            m={}
            for k,v in images.items():
                vals=labs[k][y,x]
                m[k]=dict(lab=np.median(vals,0).tolist(),rgb=np.median(v[y,x],0).tolist(),
                      lightness=np.percentile(vals[:,0],[5,50,95]).tolist(),
                      detail=float(np.mean(details[k][y,x])),
                      clipped_pct=float(100*np.mean(v[y,x].max(1)>=254)))
            for k in KEYS:
                if 'Ref' in m:
                    m[k]['dE76']=distance(m[k]['lab'],m['Ref']['lab'])
                if name=='neutral':
                    m[k]['lighting_shift']=distance(m[k]['lab'],data['front']['regions'][r][k]['lab'])
            m['n']=len(x)
            regions[r]=m
        row['regions']=regions
        row['pairs']={r+'/'+s:{k:distance(regions[r][k]['lab'],regions[s][k]['lab']) for k in images}
                     for r,s in [('Face','Fringe'),('Silk','Metal'),('Trim','Metal'),('Skin','Silk'),('Face','Eyes')]
                     if r in regions and s in regions}
        if 'Ref' in images:
            row['mean_dE76']={k:float(np.mean([m[k]['dE76'] for m in regions.values()])) for k in KEYS}
    def average(names):
        return {k:float(np.mean([data[n]['mean_dE76'][k] for n in names])) for k in KEYS}
    p=root/'probe'
    ids,_=inputs(root,read(p/'shot.json'))
    control=cv2.imread(str(p/'standard.png'),-1)
    probes={}
    for path in sorted(p.glob('*.png')):
        probe=cv2.imread(str(path),-1)
        delta=np.linalg.norm(lab(probe[:,:,2::-1])-lab(control[:,:,2::-1]),axis=2)
        selected=(control[:,:,3]>245)&(probe[:,:,3]>245)
        probes[path.stem]={'mean_change':float(delta[selected].mean())}
        for r,slots in regions_cfg.items():
            m=inside(np.isin(ids,slots),1,1)&selected
            if m.sum()>=30:
                probes[path.stem][r]=float(delta[m].mean())
    assert len(probes)==12
    q=dict(stage='SHD-01/02',artistic='PENDING',views=data,mean=average(VIEWS),
           fit=average(VIEWS[:2]),other_angles=average(VIEWS[2:]),probes=probes,
           coverage=obs,integrity=read(root/'integrity.json'),
           render={k:{n:read(root/k/(n+'.json')) for n in cfg} for k in KEYS})
    assert set(q['integrity']['graphs'])==set(KEYS)
    write(root/'measurements.json',q)
    print(q['mean'],q['other_angles'])


if __name__=='__main__':
    evaluate(Path(sys.argv[1]))
