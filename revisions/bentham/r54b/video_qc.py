"""Decode every proof. Check timing, pairs of slow frames, audio origin, and mean luminance."""
from pathlib import Path
import sys,json,subprocess
import cv2 as cv,numpy as np
folder,meta,wav=map(Path,sys.argv[1:])
cv.setNumThreads(1)
def audio(path):
    return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-ac','1','-ar','48000','-f','f32le','-']),np.float32)
source=audio(wav)
output={}
for p in sorted(folder.glob('*.mp4')):
    d=json.loads((meta/(p.stem+'.json')).read_text())
    cap=cv.VideoCapture(str(p),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    assert cap.isOpened() and cap.get(cv.CAP_PROP_FPS)==30
    means=[]; repeats=[]
    for _,a,b,repeat in d['segments']:
        for i in range(a,b+1):
            for t in range(repeat):
                ok,frame=cap.read()
                assert ok and frame.shape[:2]==(d['height'],d['width'])
                small=cv.resize(frame,(96,96),interpolation=cv.INTER_AREA)
                means.append(float(small.mean()))
                if t:repeats.append(float(cv.absdiff(small,prev).mean()))
                prev=small
    assert len(means)==d['frames'] and not cap.read()[0]
    cap.release()
    d['luma_rgb_mean_range']=[round(min(means),2),round(max(means),2)]
    if repeats:d['max_repeated_frame_mae']=round(max(repeats),4)
    if d['audio']:
        i=(d['segments'][0][1]-1)*1600
        y=audio(p)
        x=source[i:i+min(len(y),d['frames']*1600)]
        d['audio_origin_correlation']=round(float(np.corrcoef(x,y[:len(x)])[0,1]),5)
    output[p.stem]=d
    print(p.stem,len(means),d.get('audio_origin_correlation'),d.get('max_repeated_frame_mae'),flush=True)
assert len(output)==7
(meta/'video.json').write_text(json.dumps(output,indent=2)+'\n')
