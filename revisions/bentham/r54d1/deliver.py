"""Splice re-rendered medium poses in lockstep. Keep stereo WAV as master."""
import cv2 as cv,numpy as np,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"r54c1"))
from films import Film,title
from stage import cards,palette
cv.setNumThreads(1)
w=Path(sys.argv[1]);src=w/'review';out=w/'decision';out.mkdir(exist_ok=True)
names=['07-H1','08-H2','02-B-H1','04-Turns']
def cap(p):return cv.VideoCapture(str(p),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
caps=[cap(src/(n+'.mp4')) for n in names[:2]+names[3:]]+[cap(w/'B.mp4')]
videos=[Film(out/(n+'.mp4'),360 if i<2 else 720,640 if i<2 else 672,music=w/'waw 2.wav') for i,n in enumerate(names)]
for f in range(1,576):
    a,b,t,ref=[c.read()[1] for c in caps]
    ref=cv.resize(ref,(360,640),interpolation=cv.INTER_AREA)
    if 79<=f<=190 or 336<=f<=445:
        raw=cv.imread(str(w/'nc'/f'{f}.jpg'));assert raw is not None
        a=raw.copy()
        for k,(l,y,r,d) in list(cards(f))[1:]:
            cv.rectangle(a,(round(l*360),round(y*640)),(round(r*360),round(d*640)),tuple(bytes.fromhex(palette[k])[::-1]),-1)
        b=a;t[32:,:360]=raw;t[32:,360:]=a
        if f in [93,110,166,345,385,425]:cv.imwrite(str(w/f'pair{f}.jpg'),np.hstack([ref,a]))
    compare=np.hstack([title(ref,'B   /   Reference'),title(a,'H1   /   Bentham')])
    for v,frame in zip(videos,[a,b,compare,t]):v.put(frame)
    if f%100==0:print(f,flush=True)
for v in videos:v.end()
