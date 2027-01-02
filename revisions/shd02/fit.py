"""Fit bounded linear albedo responses on eroded ID masks. Never fit screen coordinates."""
import sys
from pathlib import Path
import numpy as np
import cv2
from regions import sample,inside
from recover import read,write

SETTINGS=read(Path(__file__).with_name('presets.json'))['fit']


def linear(rgb):
    a=rgb.astype('f')/255
    return np.where(a<=.04045,a/12.92,((a+.055)/1.055)**2.4)


def residual(pixels,reference):
    ok=(pixels.max(1)<250)&(reference.max(1)<250)&(pixels.mean(1)>20)&(reference.mean(1)>20)
    if ok.sum()<SETTINGS['min_pixels']:
        return None
    def quantile(arr):
        arr=linear(arr[ok])
        return np.percentile(arr,[18,50,82],axis=0)
    return np.log((.022+quantile(reference))/(.022+quantile(pixels)))


def estimate(records):
    if len(records)<SETTINGS['min_views']:
        return np.ones((3,3))
    a=np.asarray(records)
    # Sign disagreement is evidence of view dependence. Shrink rather than chase it.
    med=np.median(a,0)
    spread=np.median(abs(a-med),0)
    gain=np.sign(med)*np.maximum(abs(med)-SETTINGS['deadband'],0)
    bound=SETTINGS['max_log_ratio']
    return np.exp(np.clip(gain,-bound,bound)*SETTINGS['damping']/(1+2*spread))


def run(root):
    cfg=read(root/'profile.json')
    shots=read(root/'shots.json')
    obs=read(root/'observed.json')
    if {shots[k][0] for k in cfg['train']} & {shots[k][0] for k in cfg['validation']}:
        raise ValueError('overlap')
    data={i:[] for i in cfg['slots']}
    for name in cfg['train']:
        shot=shots[name]
        j=shot[0]
        ref=sample(cv2.imread(str(root/f'ref{j}.png')),shot)[:,:,::-1]
        mask=sample(cv2.imread(str(root/f'id{j}.png'),0),shot,True)
        img=cv2.imread(str(root/'B'/f'{name}.png'),-1)
        for i,r in cfg['slots'].items():
            if 'gain' not in r or r['role']=='cornea':
                continue
            # Pupil is behind the transparent outer eye surface.
            ids=[slot+1 for slot in r.get('visible_slots',[int(i)])]
            sel=inside(np.isin(mask,ids),1,obs[j]['margin'])&(img[:,:,3]>245)
            v=residual(img[sel,:3][:,::-1],ref[sel])
            if v is not None:
                data[i].append(v.tolist())
    for i,r in cfg['slots'].items():
        if 'gain' not in r:
            continue
        bands=estimate(data[i])
        # The bright side of a warm skin atlas may be absent in two adjacent training views.
        if 'highlight_floor' in r:
            bands[2]=np.maximum(bands[2],r['highlight_floor'])
        for key,rgb in zip(('low','mid','high'),bands):
            r[key]=rgb.round(5).tolist()
    write(root/'fit-residual.json',data)
    write(root/'regional.json',cfg)


if __name__=='__main__':
    cv2.setNumThreads(1)
    run(Path(sys.argv[1]))
