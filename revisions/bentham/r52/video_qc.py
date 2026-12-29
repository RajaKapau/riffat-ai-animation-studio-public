"""Decode every frame. Check synchronized motion, repeated slow frames and edit timing."""
import json,subprocess,sys
from pathlib import Path
import numpy as np
import cv2
cv2.setNumThreads(1)
folder=Path(sys.argv[1])
out=Path(sys.argv[2])
videos={'Bentham-AD':575,'Front':575,'Side':575,'Rear':366,'Quarter':366,'Slow':488,'Bars-ABCD':108,'Bars-D':261}
data={}
for tag,total in videos.items():
    path=folder/(tag+'.mp4')
    subprocess.run(['ffmpeg','-v','error','-xerror','-threads','2','-i',str(path),'-f','null','-'],check=True)
    meta=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_entries','stream=codec_type,duration,nb_frames,r_frame_rate,width,height','-of','json',str(path)]))['streams']
    vid=next(x for x in meta if x['codec_type']=='video')
    assert int(vid['nb_frames'])==total and vid['r_frame_rate']=='30/1'
    audio=next((x for x in meta if x['codec_type']=='audio'),None)
    if tag in ('Bentham-AD','Front','Side','Bars-D'):
        assert audio and abs(float(audio['duration'])-total/30)<.04
    else:assert not audio
    cap=cv2.VideoCapture(str(path))
    frames=[]
    while True:
        ok,rgb=cap.read()
        if not ok:break
        if tag!='Bars-D':
            y=448 if tag=='Bars-ABCD' else 472
            panels=[p[87:87+y,10:-10] for p in np.split(rgb,4,axis=1)]
        else:panels=[rgb]
        frames.append([cv2.resize(cv2.cvtColor(v,cv2.COLOR_BGR2GRAY),(52,84),interpolation=cv2.INTER_AREA) for v in panels])
    cap.release()
    assert len(frames)==total
    stack=np.array(frames,dtype='f')
    motion=np.abs(np.diff(stack,axis=0)).mean(axis=(2,3))
    res={'frames':len(frames),'size':[vid['width'],vid['height']],'fps':30,'seconds':round(total/30,4),
         'audio_seconds':float(audio['duration']) if audio else 0,
         'peak_delta_at':(motion.argmax(0)+2).tolist(),'mean_change':motion.mean(0).tolist()}
    if tag in ('Front','Side','Bentham-AD','Rear','Quarter','Bars-ABCD'):
        # Pose changes can be different sizes, but the edit beats must stay on the same frame.
        span=total if total==575 else total//3
        traces=motion[:span-1].T
        res['offset_peak_vs_A']=[]
        for current in traces[1:]:
            c=[np.corrcoef(traces[0][2:-2],current[2+i:len(current)-2+i])[0,1] for i in range(-2,3)]
            res['offset_peak_vs_A'].append(int(np.argmax(c))-2)
        assert min(res['mean_change'])>.1 and res['offset_peak_vs_A']==[0,0,0]
    if total!=575:
        skip=0 if tag=='Slow' else total//3
        res['repeated_pair_error']=float(motion[skip::2].mean())
        res['successive_pose_error']=float(motion[skip+1::2].mean())
        assert res['repeated_pair_error']<res['successive_pose_error']/10
    data[tag]=res
    print(tag,res,flush=True)
    out.write_text(json.dumps(data,indent=2)+'\n')
