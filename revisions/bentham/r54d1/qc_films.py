from timing import audio,offsets,save
import cv2 as cv,sys,numpy as np
from pathlib import Path
cv.setNumThreads(1)
w=Path(sys.argv[1]);master=audio(w/'waw 2.wav');d={}
for path in sorted((w/'decision').glob('*.mp4')):
 cap=cv.VideoCapture(str(path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1]);n=0
 assert cap.get(5)==30
 while cap.grab():n+=1
 assert n==int(cap.get(7)) and n>0
 info={'decoded':n,'dimensions':[int(cap.get(3)),int(cap.get(4))]}
 if path.name[:2] not in ['05','06']:
    assert n==575
    info['audio_lags']=offsets(audio(path),master)
 d[path.name]=info;print(path,n,flush=True)
save(w/'qc/videos.json',d)
