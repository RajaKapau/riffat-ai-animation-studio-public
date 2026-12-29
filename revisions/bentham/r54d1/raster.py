import sys,os
from pathlib import Path
import numpy as np,cv2 as cv
w=Path(sys.argv[1]);mode=sys.argv[2]
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'r54c1'))
sys.argv=['render',os.getenv("WORK_C1","output/c541"),os.getenv("R54C_SOURCE","output/c54/final"),'library']
import render as r
from direction import *
fit=np.load(w/'fit.npz');cam=fit['cam'];diag=fit['diagnostic'];x=np.load(w/'control.npy','r')
r.colors[0]=(246,238,244)
def panel(X,i,c):
 return r.draw(X,i,c)
if mode=='pilot':
    m=np.load(w/'source.npz')['world'];h=fit['h']
    ids=[8,10,15,162,164,166,225,227,229];reg=r.regions
    ref=np.load(w/'ref.npy','r')
    rows=[]
    for f in [16,55,110,166,240,385,500]:
        i=f-1;row=[ref[i]]
        for k in range(2):
            a=x[i].copy()
            for j in [1,2,0,4,7,3,6]:
                sel,wt=reg[ids[j]];a[sel]+=wt*((a[sel]-m[i,j,:3,3])@(h[k,i,j]-np.eye(3)).T)
            row.extend([cv.resize(panel(a,i,c[i]),(180,320)) for c in (cam,diag)])
        rows.append(np.hstack(row))
    cv.imwrite(str(w/'pilot.jpg'),cv.resize(np.vstack(rows),(600,1493)))
if mode=='check':
    rows=[]
    for f in [15,50,93]:
        i=f-1;row=[]
        for k in [1,2]:
            u=np.load(w/f'H{k}.npy','r')[i]
            row.extend([cv.resize(panel(u,i,c[i]),(153,272)) for c in (cam,diag)])
        rows.append(np.hstack(row))
    cv.imwrite(str(w/'check.jpg'),np.vstack(rows))
if mode=='film':
    from films import Film,title
    from stage import cards,palette
    out=w/'review';out.mkdir(exist_ok=True)
    def movie(name,width=360,height=640,sound=True):
        return Film(out/(name+'.mp4'),width,height,music=(w/'waw 2.wav' if sound else None))
    h1,h2=[np.load(w/(v+'.npy'),'r') for v in ['H1','H2']]
    vids=[movie('07-H1'),movie('08-H2'),movie('02-B-H1',720,672),movie('05-Hands',720,672,False),movie('06-Contact',720,456,False),movie('04-Turns',720,672)]
    ref=cv.VideoCapture(str(w/'B.mp4'),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    r.colors[0]=tuple(bytes.fromhex(palette[0])[::-1])
    good=set(fit['good'])
    def pair(a,b,t,u):return np.hstack([title(a,t),title(b,u)])
    for i in range(len(cam)):
        import time
        for Y in (h1,h2):
            while not np.any(Y[i,-1]):time.sleep(1)
        f=i+1;ok,b=ref.read();assert ok
        b=cv.resize(b,(360,640),interpolation=cv.INTER_AREA)
        a=panel(h1[i],i,cam[i]);d=panel(h2[i],i,cam[i]) if i<78 or 203<=i<323 or i>=457 else a.copy()
        raw=a.copy()
        for k,(l,t,rr,bb) in list(cards(f))[1:]:
            for img in (a,d):cv.rectangle(img,(round(l*360),round(t*640)),(round(rr*360),round(bb*640)),tuple(bytes.fromhex(palette[k])[::-1]),-1)
        vids[0].put(a);vids[1].put(d);vids[2].put(pair(b,a,'B   /   Reference','H1   /   Bentham'))
        vids[5].put(pair(raw,a,'1:1   /   Rotation','1:1   /   Hidden'))
        if i in good and (f<=63 or 204<=f<=323 or f>=458):
            if f<=55 or 205<=f<=262 or 465<=f<=516:
                u,v=[panel(Y[i],i,diag[i]) for Y in (h1,h2)]
                vids[3].put(pair(u,v,'H1   /   Behind','H2   /   Front'))
                vids[4].put(pair(panel(x[i],i,diag[i])[150:574],u[150:574],'Source','H1'))
        if f in [16,55,93,110,166,208,240,276,345,385,425,500,541]:
            cv.imwrite(str(w/f'pair{f}.jpg'),np.hstack([b,a]))
        if i%50==0:print(f,flush=True)
    for v in vids:v.end()
if mode=='nc':
    from stage import cards,palette
    h=np.load(w/'H1.npy','r')
    r.colors[0]=tuple(bytes.fromhex(palette[0])[::-1])
    (w/'nc').mkdir(exist_ok=True)
    for i in list(range(78,190))+list(range(335,445)):
        img=panel(h[i],i,cam[i])
        cv.imwrite(str(w/'nc'/f'{i+1}.jpg'),img,[cv.IMWRITE_JPEG_QUALITY,96])
        if i%50==0:print(i,flush=True)
