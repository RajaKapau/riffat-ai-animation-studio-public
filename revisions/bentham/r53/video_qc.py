"""Decode complete movies, compare time signatures, check 2x repetitions and test audio cuts."""
import subprocess,json,sys
from pathlib import Path
import cv2,numpy as np
cv2.setNumThreads(1)
root,out=map(Path,sys.argv[1:])
results={}
for tag in ['Bars-AD','Bars-ABCD','Bars-D','Front','Side','Rear','Detail','Deviation']:
    path=root/(tag+'.mp4')
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,nb_frames,r_frame_rate,width,height,duration','-of','json',str(path)]))['streams']
    v=next(x for x in meta if x['codec_type']=='video')
    snd=next((x for x in meta if x['codec_type']=='audio'),None)
    n=30 if tag=='Bars-ABCD' else 78
    assert v['r_frame_rate']=='30/1' and int(v['nb_frames'])==3*n
    subprocess.run(['ffmpeg','-v','error','-xerror','-threads','1','-i',str(path),'-f','null','-'],check=True)
    r=dict(width=v['width'],height=v['height'],frames=n*3,seconds=n/10,fps=30)
    if tag.startswith('Bars-'):
        assert snd and abs(float(snd['duration'])-n/10)<.01
        wav=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(path),'-vn','-ac','1','-ar','48000','-f','f32le','-']),dtype='f')
        original=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-i',str(root.parent/'package/waw 2.wav'),'-ac','1','-f','f32le','-']),dtype='f')
        seq=list(range(67,97)) if n==30 else [*range(60,111),*range(211,238)]
        cut=np.concatenate([original[(i-1)*1600:i*1600] for i in seq])
        r['audio_correlation']=float(np.corrcoef(wav[:len(cut)],cut)[0,1])
        r['silent_tail_rms']=float(np.sqrt(np.mean(wav[len(cut)+2048:]**2)))
        assert r['audio_correlation']>.95 and r['silent_tail_rms']<.001
    else:assert not snd
    frames=[]
    cap=cv2.VideoCapture(str(path))
    while True:
        ok,frame=cap.read()
        if not ok:break
        if tag=='Bars-AD':crops=[frame[110:728,x:x+348] for x in [10,366]]
        elif tag=='Bars-ABCD':crops=[frame[y:y+448,x:x+252] for y in (100,584) for x in (8,268)]
        elif tag in ['Front','Side','Rear']:crops=[frame[y:y+504,32:536] for y in (101,644)]
        elif tag=='Detail':crops=[frame[112:980,x:x+296] for x in [8,312]]
        else:crops=[frame]
        frames.append([cv2.resize(cv2.cvtColor(c,cv2.COLOR_BGR2GRAY),(80,106),interpolation=cv2.INTER_AREA) for c in crops])
    cap.release()
    assert len(frames)==3*n
    pix=np.array(frames,dtype='f')
    delta=abs(np.diff(pix,axis=0)).mean((2,3))
    r['repeat_error']=float(delta[n::2].mean())
    r['motion_error']=float(delta[n+1::2].mean())
    assert r['repeat_error']<.10*r['motion_error']
    r['panel_offsets']=[]
    for other in delta[:n-1,1:].T:
        line=delta[:n-1,0]
        offset=np.argmax([np.corrcoef(other[2:-2],line[2+j:len(line)-2+j])[0,1] for j in range(-2,3)])-2
        r['panel_offsets'].append(int(offset))
        assert offset==0
    results[tag]=r
    print(tag,r,flush=True)
    out.write_text(json.dumps(results,indent=2)+'\n')
