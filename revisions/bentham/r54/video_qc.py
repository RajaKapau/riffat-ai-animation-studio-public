"""Decode the entire review. Match music and confirm synchronized comparison panels."""
import json,sys,subprocess as sp
from pathlib import Path
import cv2,numpy as np
cv2.setNumThreads(1)
folder,out=map(Path,sys.argv[1:])

def pcm(p):
    return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-xerror','-i',str(p),'-vn','-ac','1','-ar','48000','-f','f32le','-']),dtype='f')
ref=pcm(folder.parent/'package/waw 2.wav')
assert len(ref)==919488
base={}
summary={}
for k in ['A','B','C','D','E','AE','ABCDE']:
    p=folder/f'R54-{k}.mp4'
    meta=json.loads(sp.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,width,height,duration,nb_frames,r_frame_rate,start_time','-of','json',str(p)]))['streams']
    v,a=meta
    assert v['r_frame_rate']=='30/1' and a['codec_type']=='audio'
    assert all(float(t['start_time'])==0 and abs(float(t['duration'])-575/30)<.002 for t in [v,a])
    corr=float(np.corrcoef(ref,pcm(p)[:len(ref)])[0,1])
    assert corr>.98
    cap=cv2.VideoCapture(str(p))
    image=[]
    while True:
        ok,pix=cap.read()
        if not ok:break
        w,h=(252,448) if len(k)==5 else (360,640)
        panels=[]
        for j,name in enumerate(k):
            x,y=(12+j%3*(w+12),84+j//3*(h+44)) if len(k)>1 else (0,0)
            patch=pix[y:y+h,x:x+w]
            panels.append(cv2.resize(cv2.cvtColor(patch,cv2.COLOR_BGR2GRAY),(45,80),interpolation=cv2.INTER_AREA))
        image.append(panels)
    cap.release()
    assert len(image)==575
    data=np.asarray(image,'f')
    assert data.std((2,3)).min()>8
    offsets=[]
    for j,name in enumerate(k):
        if len(k)==1:base[k]=data[:,j]
        else:
            diffs=[np.mean(abs(data[2:-2,j]-base[name][2+i:573+i])) for i in range(-2,3)]
            offsets.append(int(np.argmin(diffs)-2))
            assert offsets[-1]==0
    summary[k]=dict(frames=len(image),size=[v['width'],v['height']],fps=30,audio_correlation=corr,offsets=offsets)
    print(k,summary[k],flush=True)
out.write_text(json.dumps(summary,indent=2)+'\n')
