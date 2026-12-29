"""Decode complete review files, screen for empty or held frames and correlate the music."""
from pathlib import Path
import subprocess,json,sys,numpy as np,cv2 as cv
from scipy.signal import correlate
cv.setNumThreads(1)
def sound(p):
    return np.frombuffer(subprocess.check_output(['ffmpeg','-loglevel','error','-i',str(p),'-vn','-ar','48000','-ac','1','-f','f32le','-']),np.float32)
def qc(folder,ref):
    src=sound(ref);res={}
    for p in sorted(folder.glob('*.mp4')):
        meta=json.loads(subprocess.check_output(['ffprobe','-loglevel','error','-show_entries','stream=codec_type,nb_frames,start_time,duration,avg_frame_rate,width,height','-of','json',str(p)]))['streams']
        video=meta[0];full=p.name.startswith(('Edit-','Sync'))
        assert video['avg_frame_rate']=='30/1'
        cap=cv.VideoCapture(str(p),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        n=0;blank=[];held=[];old=None
        while True:
            ok,v=cap.read()
            if not ok:break
            n+=1
            if np.ptp(v)<8:blank.append(n)
            if old is not None and np.array_equal(old,v):held.append(n)
            old=v
        cap.release()
        assert n==int(video['nb_frames']) and n>0 and not blank
        entry=res[p.name]=dict(streams=meta,decoded=n,blank=blank,duplicates=held)
        if full:
            assert n==575 and not held and len(meta)==2
            assert abs(float(meta[1]['duration'])-575/30)<.002
            y=sound(p);corr=[]
            for f in [1,4,7,11,15,18]:
                i=f*48000;x=src[i:i+24000]
                yy=y[i-512:i+24512];scores=correlate(yy,x,mode='valid',method='fft')
                lag=int(scores.argmax());c=scores[lag]/np.linalg.norm(x)/np.linalg.norm(yy[lag:lag+len(x)])
                corr.append([lag-512,round(float(c),6)])
            entry['offset_samples_correlation']=corr
        print(p.name,n,len(held),flush=True)
    return res
if __name__=='__main__':
    dest=Path(sys.argv[1])
    (dest/'videos.json').write_text(json.dumps(qc(dest,Path(sys.argv[2])),indent=2))
