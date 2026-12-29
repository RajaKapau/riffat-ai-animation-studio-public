from timing import audio, offsets, probe
from pathlib import Path
import numpy as np, cv2 as cv,sys,json,subprocess as sp
d,w=map(Path,sys.argv[1:3])
r=w/'review'
reference=audio(d/'waw 2.wav')
assert len(reference)==919488
result={}
frames=[16,61,71,78,110,158,198,200,204,209,240,309,319,327,334,342,350,364,450,452,457,464,503,575]
videos=sorted(r.glob('*.mp4'))
assert len(videos)==5
for p in videos:
    info=probe(p)
    assert np.allclose([float(f['best_effort_timestamp_time']) for f in info['frames']],np.arange(575)/30,atol=1e-6)
    cap=cv.VideoCapture(str(p),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
    samples=[]
    for i in range(1,576):
        ok,img=cap.read()
        assert ok
        if i in frames:
            if p.stem=='Compare':
                if i in [158,503,309]:cv.imwrite(str(w/f'compare-{i}.jpg'),img)
            else:samples.append(cv.resize(img,(108,192),interpolation=cv.INTER_AREA))
    assert not cap.read()[0]
    cap.release()
    if samples:cv.imwrite(str(w/(p.stem+'.jpg')),np.vstack([np.hstack(samples[i:i+6]) for i in range(0,24,6)]))
    lag=offsets(audio(p),reference)
    assert len(lag)==7 and all(t==0 and c>.97 for _,t,c in lag)
    result[p.name]=dict(decoded=575,offsets=lag,video=info['streams'][0])
    print(p.name,flush=True)
# Diagnostic excerpts only. The five normal-speed films retain all source audio.
slow=r/'Diagnostic-050.webm'
sp.run(['ffmpeg','-v','error','-y','-i',str(r/'Compare.mp4'),'-an','-vf',
        "select='between(n,57,79)+between(n,148,167)+between(n,299,319)+between(n,494,514)',setpts=2*N/(30*TB)",
        '-r','15','-c:v','libvpx-vp9','-threads','2','-speed','5','-crf','25','-b:v','0',str(slow)],check=True)
pts=[float(f['best_effort_timestamp_time']) for f in probe(slow)['frames']]
assert len(pts)==85 and np.allclose(pts,np.arange(85)/15,atol=.001)
result[slow.name]=dict(frames=len(pts),fps=15)
(w/'videos.json').write_text(json.dumps(result,indent=2))
