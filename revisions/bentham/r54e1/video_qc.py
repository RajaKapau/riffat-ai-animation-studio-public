from timing import audio,offsets,probe
from pathlib import Path
import cv2 as cv,numpy as np,json,sys
d,w=map(Path,sys.argv[1:3])
cv.setNumThreads(1)
reference=audio(d/'waw 2.wav')
assert len(reference)==919488
result={}
for name in ['MG-A','MG-B','MG-C','G30','G35','H30','H35','Compare-Bounce']:
    p=w/'review'/(name+'.mp4')
    info=probe(p)
    times=np.array([float(f['best_effort_timestamp_time']) for f in info['frames']])
    assert len(times)==575 and np.max(abs(times-np.arange(575)/30))<1e-6
    lag=offsets(audio(p),reference)
    assert len(lag)==7 and all(x==0 and y>.97 for _,x,y in lag)
    cap=cv.VideoCapture(str(p),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    stills=[]
    for i in range(1,576):
        ok,img=cap.read()
        assert ok
        if i in [1,16,61,70,77,110,194,202,209,240,319,327,334,343,387,446,452,458,464,503,530,546,565,575]:
            stills.append(cv.resize(img,(135,240) if name!='Compare-Bounce' else (270,240),interpolation=cv.INTER_AREA))
    assert not cap.read()[0]
    cap.release()
    cv.imwrite(str(w/(name+'.jpg')),np.vstack([np.hstack(stills[i:i+6]) for i in range(0,24,6)]))
    evidence=dict(decoded=len(times),offsets=lag,video=info['streams'][0])
    if name.startswith('MG-'):
        a=np.loadtxt(w/(name+'.csv'),delimiter=',')
        assert a.shape==(575,5) and np.array_equal(a[:,0],np.arange(1,576)) and np.isfinite(a).all()
        evidence.update(opaque_changes=0,edge_range_percentiles=np.percentile(a[:,1],[0,50,100]).tolist(),
            loop_mae=a[0,2],peak_mae=a[:,2].max(),peak_frame=int(a[:,2].argmax()+1))
    result[name]=evidence
    print(name,flush=True)
(w/'videos.json').write_text(json.dumps(result,indent=2))
