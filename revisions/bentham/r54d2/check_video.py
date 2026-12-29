from timing import audio,offsets,save
import cv2 as cv,sys,numpy as np
from pathlib import Path
cv.setNumThreads(1)
w=Path(sys.argv[1]);master=audio(w/'waw 2.wav');d={}
for path in sorted((w/'review').glob('*.mp4')):
 idx=int(path.name[:2])
 cap=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1]);n=0;frames=[]
 assert cap.get(5)==30
 while True:
    ok,x=cap.read()
    if not ok:break
    n+=1
    if idx<=2 and n in [16,61,71,72,110,193,197,205,240,324,326,327,350,455,463,573]:
        frames.append(cv.resize(x,(151,268)))
    if idx==6 and n in [13,54,65,94]:
        frames.append(cv.resize(x,(360,312)))
 assert n==int(cap.get(7))==[0,575,575,183,128,256,111][idx]
 info={'decoded':n,'dimensions':[int(cap.get(3)),int(cap.get(4))]}
 if idx<=2:
    info['audio_lags']=offsets(audio(path),master)
    assert all(x[1]==0 and x[2]>.97 for x in info['audio_lags'])
    cv.imwrite(str(w/f'decoded{idx}.jpg'),np.vstack([np.hstack(frames[i:i+4]) for i in range(0,16,4)]))
 if idx==6:cv.imwrite(str(w/'arm.jpg'),np.vstack([np.hstack(frames[:2]),np.hstack(frames[2:])]))
 d[path.name]=info;print(path,n,flush=True)
assert len(d)==6
save(w/'qc/videos.json',d)
