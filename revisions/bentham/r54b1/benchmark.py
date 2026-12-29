"""Head-compensated 2D cues in the supplied Endfield clip. No ground-truth segmentation."""
import numpy as np, cv2 as cv, sys, json, hashlib
from pathlib import Path
from relative import estimate,tip
def run(src,w):
    images=np.load(src/'x.npy','r')
    assert images.shape[1:3]==(720,720)
    width=88
    gray=lambda i:cv.cvtColor(images[i-1],cv.COLOR_BGR2GRAY)
    a=gray(95)
    # Fixed regions on the 720 square. Do not include distinct ear motion.
    masks={'fringe':(313,146,416,190),'crown':(325,112,395,145),
           'outer_left':(277,186,311,261),'outer_right':(407,187,429,270),
           'long_lock':(260,266,290,345)}
    results={'sha':hashlib.sha256((src/'ref.mp4').read_bytes()).hexdigest(),
             'width':width,'features':{},'tip':[],'edge':[]}
    samples={}
    for f,point in tip.items():
        b=gray(f)
        M,n,err=estimate(a,b,(314,181,402,264))
        samples[f]=M
        delta=(point-M@np.r_[tip[95],1])/width
        results['tip'].append([f,n,round(err/width,4),*delta.round(4)])
        im=cv.warpAffine(b,M,(720,720),flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP)
        rows=im[210:251,250:467]<218
        left=rows.argmax(1)+250
        right=466-rows[:,::-1].argmax(1)
        results['edge'].append([f,round(np.median(left)/width,4),round(np.median(right)/width,4)])
    for tag,(x,y,r,t) in masks.items():
        points=cv.goodFeaturesToTrack(a[y:t,x:r],60,.003,3)
        if points is None:continue
        base=points.reshape(-1,2)+np.float32([x,y])
        q=base.copy()
        amp=[]
        for f in range(96,128):
            b=gray(f);prev=gray(f-1)
            args=dict(winSize=(13,13),maxLevel=2)
            target,k,_=cv.calcOpticalFlowPyrLK(prev,b,q,None,**args)
            back,l,_=cv.calcOpticalFlowPyrLK(b,prev,target,None,**args)
            good=(k[:,0]*l[:,0]>0)&(np.linalg.norm(back-q,axis=1)<1.)
            q=target[good];base=base[good]
            amp=[x[good] for x in amp]
            if not len(q):break
            if f in samples:
                M=samples[f]
                amp.append(np.linalg.norm(q-(base@M[:,:2].T+M[:,2]),axis=1)/width)
        if len(q):results['features'][tag]=[len(q),*np.percentile(np.mean(amp,axis=0),[25,50,75]).round(4)]
    print(results['features'],results['edge'][:12],results['tip'][:12])
    (w/'qc/reference.json').write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':run(*map(Path,sys.argv[1:]))
