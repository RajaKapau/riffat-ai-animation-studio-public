"""Private analysis only. No media is written to Git. Frame IDs start at 1."""
from pathlib import Path
import json,sys,subprocess,hashlib
import cv2 as cv
import numpy as np
from scipy.signal import correlate
from scipy.io.wavfile import read
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'r54'))
from cues import audio
cv.setNumThreads(1)
def frames(file):
    cap=cv.VideoCapture(str(file))
    assert cap.isOpened() and cap.get(cv.CAP_PROP_FPS)==30
    while True:
        ok,pix=cap.read()
        if not ok:break
        yield pix
    cap.release()

def unpack(file,dst):
    out=np.lib.format.open_memmap(dst,mode='w+',dtype='uint8',shape=(573,720,720,3))
    for i,frame in enumerate(frames(file)):out[i]=frame
    assert i==572
    out.flush()
    return out

def proportions(pix,colors,step=5):
    rgb=pix[::step,::step,::-1].astype('i2')
    return [np.mean(np.max(np.abs(rgb-c),axis=2)<=16) for c in colors]

def motion_summary(x):
    result=[]
    for i,v in enumerate(x):
        y=v[::4,::4]
        delta=0 if not i else cv.absdiff(y,x[i-1,::4,::4]).mean()
        match=-1 if i<253 else cv.absdiff(y,x[i-253,::4,::4]).mean()
        # Largest horizontal discontinuity in the centre, only meaningful in a confirmed wipe.
        band=v[:,170:645,0].astype('f')
        line=np.abs(np.diff(band,axis=0)).mean(1)
        profile=(v[120:280,::2,2]<122).sum(0)
        dark=np.flatnonzero(profile>16)
        result.append([i+1,i/30,delta,match,np.argmax(line)+1,line.max(),dark[-1]*2 if len(dark) else -1])
    return np.array(result)

def main(path,review,wav,dest):
    dest.mkdir(exist_ok=True,parents=True)
    src=unpack(path,'x.npy')
    subprocess.run(['ffmpeg','-v','error','-y','-i',str(path),'-ac','1','-ar','48000','-vn','ref.wav'],check=True)
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=nb_frames,r_frame_rate,start_time,width,height,duration,codec_name','-of','json',str(path)]))
    a=audio('ref.wav',30,len(src))
    def signal(f):
        sr,y=read(str(f))
        assert sr==48000
        return y.astype(float).reshape(len(y),-1).mean(1)
    u=signal(wav)
    r=signal('ref.wav')
    alignment=[]
    for t in range(0,19,3):
        y=r[t*48000:(t+1)*48000]
        peak=int(np.argmax(correlate(u,y,mode='valid')))
        alignment.append([t,peak-48000*t,round(float(np.corrcoef(y,u[peak:peak+len(y)])[0,1]),4)])
    colors=[[[255,255,255],[148,178,201]],[[126,64,194],[235,128,158],[121,196,221]]]
    ref=np.array([proportions(v,colors[0]) for v in src])
    current=np.array([proportions(v,colors[1]) for v in frames(review)])
    assert len(current)==575
    measures=motion_summary(src)
    np.savetxt(dest/'reference.csv',np.c_[measures,ref],delimiter=',',fmt='%.5f',comments='',
               header='frame,time,mae_previous,mae_lag253,horizontal_edge_y,contrast,right_dark_x,white,blue')
    boundaries=[(1,73),(74,80),(81,196),(197,208),(209,326),(327,333),(334,449),(450,461),(462,573)]
    stats={f'{f}-{g}':np.round(100*ref[f-1:g].mean(0),2).tolist() for f,g in boundaries}
    report=dict(meta,reference_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),audio=a,
                alignment_sec_samples_corr=alignment,palettes=colors,ref_percent=stats,
                ref_total=np.round(100*ref.mean(0),2).tolist(),
                A_total=np.round(100*current.mean(0),2).tolist(),
                A_two_or_more_5percent=int(((current>.05).sum(1)>=2).sum()),
                A_all_three_5percent=int(((current>.05).sum(1)==3).sum()),
                repeat_MAE=np.percentile(measures[334:573,3],[0,50,100]).round(3).tolist())
    (dest/'reference.json').write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__':main(*map(Path,sys.argv[1:]))
