"""2D similarity compensation using bidirectional LK on parent-region corners."""
import cv2 as cv
import numpy as np
import json,sys
from pathlib import Path
cv.setNumThreads(1)

def estimate(a,b,box):
    x,y,r,t=box
    points=cv.goodFeaturesToTrack(a[y:t,x:r],120,.008,5).reshape(-1,2)+np.float32([x,y])
    args=dict(winSize=(21,21),maxLevel=2)
    q,ok,_=cv.calcOpticalFlowPyrLK(a,b,points,None,**args)
    back,good,_=cv.calcOpticalFlowPyrLK(b,a,q,None,**args)
    valid=(ok[:,0]*good[:,0]>0)&(np.linalg.norm(points-back,axis=1)<1.4)
    if valid.sum()<3:raise ValueError(box)
    m,inliers=cv.estimateAffinePartial2D(points[valid],q[valid],method=cv.RANSAC,ransacReprojThreshold=2)
    keep=inliers.ravel()>0
    err=np.linalg.norm(points[valid][keep]@m[:,:2].T+m[:,2]-q[valid][keep],axis=1)
    return m,int(keep.sum()),float(np.median(err))

# Manual landmarks on the 720 square, one-based. Visibility reviewed on consecutive frames.
tip={95:[271,342],98:[273,356],101:[278,360],104:[279,350],107:[277,336],110:[281,334],
     113:[288,354],116:[298,365],119:[310,360],122:[337,352],125:[341,356],127:[339,358],
     128:[339,357],131:[339,369],134:[343,366],137:[355,355],140:[348,346],143:[335,352],
     146:[332,369],149:[337,378],152:[346,376],155:[344,361],158:[342,356],161:[337,370]}
def analyse(src,dest):
    x=np.load(src,'r')
    get=lambda f:cv.cvtColor(x[f-1],cv.COLOR_BGR2GRAY)
    groups={'face':(314,181,402,264),'belt':(265,395,395,441)}
    details={}
    for label,box in groups.items():
        results=[]
        for f,p in tip.items():
            M,n,e=estimate(get(95),get(f),box)
            pred=M@np.r_[tip[95],1]
            results.append([f,n,e,*p,*(p-pred),*(M@np.r_[355,215,1]),np.degrees(np.arctan2(M[1,0],M[0,0]))])
        details[label]=np.round(results,2).tolist()
    pairs={}
    for key,f,g,parent,p,q in [
            ('strand',95,127,groups['face'],tip[95],tip[127]),
            ('jacket_corner',95,127,groups['belt'],(205,617),(205,617)),
            ('strap',95,110,groups['belt'],(291,510),(298,493)),
            ('pendant',95,107,(305,259,371,310),(336,336),(337,330))]:
        m,n,e=estimate(get(f),get(g),parent)
        r=q-m@np.r_[p,1]
        pairs[key]=dict(frames=[f,g],support=n,median_error=round(e,2),p=p,q=q,delta=np.round(r,2).tolist())
    report=dict(columns=['frame','inliers','median_error_px','tip_x','tip_y','residual_x','residual_y','anchor_x','anchor_y','angle_deg'],observations=details,pairs=pairs)
    dest.write_text(json.dumps(report,indent=2)+'\n')
    print(pairs)
    for key,rows in details.items():
        print(key,[(int(f),int(n),round(xx)) for f,n,e,u,v,xx,yy,*rest in rows])
if __name__=='__main__':analyse(*map(Path,sys.argv[1:]))
