"""Display-space denoise isolated passes, protect original alpha, composite locked MG-B."""
from pathlib import Path
import sys,numpy as np,cv2 as cv,oidn
from graphics import Graphics,composite
cv.setNumThreads(1)
LOW=[16,110,334,351,490,503]
HIGH=[16,110,503]
TAGS=['Base','V1','V2','V3']

def clean(src,mode,dev):
    a=src[:,:,3:]/65535.
    rgb=src[:,:,2::-1]/65535.
    # OIDN RT expects linear RGB. Retain a small fraction of real high-frequency details.
    x=np.ascontiguousarray((np.clip(rgb,0,1)**2.2)*a,'f')
    out=np.empty_like(x)
    h,w=x.shape[:2]
    f=oidn.NewFilter(dev,'RT')
    for name,v in [('color',x),('output',out)]:
        oidn.SetSharedFilterImage(f,name,v,oidn.FORMAT_FLOAT3,w,h)
    oidn.CommitFilter(f)
    oidn.ExecuteFilter(f)
    assert not oidn.GetDeviceError(dev) and np.isfinite(out).all()
    oidn.ReleaseFilter(f)
    base=np.clip(out,0,1)**(1/2.2)
    den=base+.11*(base-cv.GaussianBlur(base,(5,5),1.05))
    k=.12 if mode=='low' else .18
    return np.where(a<.995,rgb,den*(1-k)+k*rgb)

def build(y,mode,tags):
    q=np.loadtxt(y.parent/'R5.4E.1/score.csv',delimiter=',')
    g=Graphics()
    dev=oidn.NewDevice();oidn.CommitDevice(dev)
    rows=[]
    for frame in (LOW if mode=='low' else HIGH):
        row=[]
        bg=g.render('B',q[frame-1])
        for tag in tags:
            src=cv.imread(str(y/mode/f'{tag}-{frame}.png'),cv.IMREAD_UNCHANGED)
            assert src.dtype==np.uint16 and src.shape[2]==4
            rgb=clean(src,mode,dev)
            a=src[:,:,3:]/65535.
            plate=np.clip(np.rint(np.concatenate([rgb*a,a],axis=2)*255),0,255).astype('u1')
            # Matched E1 silhouette shadow at the original design scale.
            if mode=='low':
                out=composite(bg,cv.resize(plate,(540,960),interpolation=cv.INTER_LINEAR))
                out=cv.resize(out,(324,576),interpolation=cv.INTER_AREA)
            else:
                alpha=cv.resize(plate[:,:,3],(135,240),interpolation=cv.INTER_AREA)
                sh=cv.warpAffine(cv.GaussianBlur(alpha,(17,17),3.6),np.float32([[4,0,8],[0,4,14]]),(540,960))
                shaded=cv.subtract(bg,cv.merge([sh//22,sh//10,sh//12]))
                back=cv.resize(shaded,(plate.shape[1],plate.shape[0]),interpolation=cv.INTER_CUBIC)
                out=np.clip(np.rint(255*rgb[:,:,::-1]*a+back*(1-a)),0,255).astype('u1')
            cv.imwrite(str(y/mode/f'{tag}-{frame}-MG.png'),out)
            row.append(out)
        rows.append(np.hstack(row))
    oidn.ReleaseDevice(dev)
    if mode=='low' and len(tags)==1:cv.imwrite(str(y/(tags[0]+'-grid.jpg')),np.vstack([np.hstack(rows[:3]),np.hstack(rows[3:])]))
if __name__=='__main__':build(Path(sys.argv[1]),sys.argv[2],sys.argv[3:] or TAGS)
