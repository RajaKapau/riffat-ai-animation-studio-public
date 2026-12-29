"""Proof of timing, shape hierarchy and protected gestures, not material reference."""
from motif import *
import cv2 as cv,numpy as np,sys
from films import Film,title
cv.setNumThreads(1)
w=Path(sys.argv[1]);size=(360,640)
col=[tuple(bytes.fromhex(v)[::-1]) for v in PALETTE]
def composite(f,mode):
    image=cv.imread(str(w/'clean'/f'{f:04d}.png'),-1)
    plate=np.empty((640,360,3),np.uint8);plate[:]=(244,248,250)
    mask=image[:,:,3];overlap=0
    if mode=='A':cv.copyTo(image[:,:,:3],mask,plate);return plate,0
    done=False
    for name,shape,k,z,x,y,r,angle,spin in layout(f,mode):
        if z<1 and not done:
            cv.copyTo(image[:,:,:3],mask,plate);done=True
        if shape=='ring':
            cv.circle(plate,(round(180+640*x),round(320-640*y)),round(640*r),col[k],1,cv.LINE_AA)
            continue
        if shape=='disc':
            cv.circle(plate,(round(180+640*x),round(320-640*y)),round(640*r),col[k],-1,cv.LINE_AA)
            continue
        co,si=cos(angle),sin(angle)
        for j,face in model(shape,k):
            pts=[]
            for a,b,h in face:
                u=(cos(spin)*a+sin(spin)*h)*(.21 if shape=='sash' else r);v=b*r
                pts.append([180+640*(x+co*u-si*v),320-640*(y+si*u+co*v)])
            poly=np.rint(np.array(pts)*16).astype('i')
            cv.fillPoly(plate,[poly],col[j],cv.LINE_AA,4)
            if z<1:
                guard=np.zeros_like(mask);cv.fillPoly(guard,[poly],255,cv.LINE_AA,4)
                overlap+=int(np.count_nonzero((mask>0)&(guard>0)))
    return plate,overlap
if __name__=='__main__':
    if sys.argv[2]=='pilot':
        for f in (7,77,117,225,350,490):
            row=[title(composite(f,k)[0],k+'   F%03d'%f) for k in 'ABC']
            cv.imwrite(str(w/f'pilot{f}.jpg'),np.hstack(row))
    else:
        mode=sys.argv[2];dest=w/'review'
        movie=Film(dest/'Bentham.mp4',*size,music=w/'src/waw 2.wav')
        comparisons=Film(dest/'Choices.mp4',3*252,480)
        overlap=[];jump=[];first=None
        for f in range(1,576):
            a,px=composite(f,mode);overlap.append(px)
            if f>1:jump.append(float(cv.absdiff(prev,a).mean()))
            else:first=a
            prev=a
            movie.put(a)
            if f<31 or 65<=f<=88 or 184<=f<=211 or 325<=f<=352 or 439<=f<=469 or f>=556:
                comparisons.put(np.hstack([title(cv.resize(composite(f,k)[0],(252,448),interpolation=cv.INTER_AREA),k+'   F%03d'%f) for k in 'ABC']))
        movie.end();comparisons.end()
        result=dict(mode=mode,overlap=overlap,diff=jump,wrap=float(cv.absdiff(prev,first).mean()))
        (w/'qc/graphics.json').write_text(json.dumps(result))
        print('overlap, diff, wrap',sum(overlap),np.percentile(jump,[50,95,100]),result['wrap'])
