"""Compare locked head crops. IDs from SHD-02 approximate support, not mixed-alpha truth."""
import sys
from pathlib import Path
import numpy as np
import cv2
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'shd02'))
from quality import stats,inputs,lab,distance,inside,read,write
from recover import sha

KEYS='ABC'
VIEWS=['face','left','right','length']
STRESS=['front','side','rear']


def edge(rgb,box):
    x,y,w,h=box
    patch=rgb[y:y+h,x:x+w]
    a=cv2.cvtColor(patch,cv2.COLOR_RGB2GRAY).astype('f')
    dx=np.abs(np.diff(a,axis=1))
    return dict(p95=float(np.percentile(dx,95)),p99=float(np.percentile(dx,99)),
                mean=float(dx.mean()),range90=float(np.ptp(np.percentile(a,[5,95]))))


def isolation(root,cfg):
    def image(k):
        return cv2.imread(str(root/'probes'/(k+'.png')))[:,:,::-1]
    a=image('control')
    data={}
    x,y,w,h=cfg['test_patch']
    for k in ('control','no_self','no_cast','soft_sdf','terminator','forward_normal','unlit','rotate'):
        b=image(k)
        delta=cv2.absdiff(a,b)[y:y+h,x:x+w]
        data[k]=dict(change=float(delta.mean()),p95=float(np.percentile(delta,95)),
                     boundary=edge(b,cfg['probe_edge']))
    return data


def measure(root,src):
    p=read(root/'head.json')
    cv2.setNumThreads(1)
    manifest=read(src/'sources.json')
    for name in ['fit.json','mapping.json']+[f'ref{i}.png' for i in range(17)]:
        assert sha(src/name)==manifest[name]['sha256']
    for name in ['fit.json','mapping.json']:
        assert sha(root/name)==sha(src/name)
    assert sha(root/'A.blend')==sha(src/'C.blend')
    assert sha(root/'A/face.png')==sha(src/'C/face.png')
    parent=read(src/'profile.json')['regions']
    roles={k:parent[k] for k in ('Face','Eyes','Fringe','Length')}
    obs=read(src/'observed.json')
    out={}
    for name,item in p['shots'].items():
        shot=item['camera']
        ids,ref=inputs(src,shot)
        margin=max(2,round(obs[shot[0]]['margin']*shot[2]/shot[1][2]))
        images={}
        alpha={}
        times={}
        for k in KEYS:
            file=root/k/(name+'.png')
            im=cv2.imread(str(file),-1)
            assert im.shape==(shot[3],shot[2],4)
            times[k]=read(file.with_suffix('.json'))
            assert times[k]['spp']==shot[-1]
            images[k]=im[:,:,2::-1].copy()
            alpha[k]=im[:,:,3]
        opaque=np.minimum.reduce(list(alpha.values()))>=246
        # Save the separate silhouette test before eroding supports.
        changes={k:int(np.count_nonzero((alpha[k]>127)!=(alpha['A']>127))) for k in KEYS}
        row=out[name]=dict(camera=shot,margin=margin,alpha_crossings=changes,
                           cost=times,regions={},frame={k:stats(a,opaque) for k,a in images.items()})
        if name in ('face','eyes','left','right'):
            row['edges']={k:edge(a,p['edges'][name]) for k,a in images.items()}
        if name in VIEWS:
            images['Ref']=ref
        for region,slots in roles.items():
            mask=inside(np.isin(ids,slots),1,margin)&opaque
            if mask.sum()<96:
                continue
            values={k:stats(image,mask) for k,image in images.items()}
            for k in KEYS:
                if 'Ref' in images:
                    values[k]['de76']=distance(values[k]['lab'],values['Ref']['lab'])
            row['regions'][region]=values
        if name=='eyes':
            row['eye_zones']={}
            for zone,(x,y,w,h) in p['eyes'].items():
                m=np.zeros_like(opaque)
                m[y:y+h,x:x+w]=True
                m&=inside(np.isin(ids,roles['Eyes']),1,2)
                row['eye_zones'][zone]={}
                for k,v in images.items():
                    assert m.sum()>96
                    a=stats(v,m)
                    a.update(alpha_holes=int(np.sum(alpha[k][m]<245)),
                             light_pixels=int(np.sum((v[m].min(1)>190))))
                    row['eye_zones'][zone][k]=a
        if 'Ref' in images:
            row['mean']={k:float(np.mean([r[k]['de76'] for r in row['regions'].values()])) for k in KEYS}
    means={k:float(np.mean([out[v]['mean'][k] for v in VIEWS])) for k in KEYS}
    return dict(views=out,mean=means,isolation=isolation(root,p),integrity=read(root/'integrity.json'),
                views_used=VIEWS,baseline_reused=['A/face.png'],reference_count=len(obs))


if __name__=='__main__':
    root,src=map(Path,sys.argv[1:])
    write(root/'measurements.json',measure(root,src))
