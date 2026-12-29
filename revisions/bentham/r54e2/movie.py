"""Use the unpacked, locked MG-B shader. Preserve source PTS and all original audio samples."""
from pathlib import Path
import sys,json,numpy as np,cv2 as cv
from timing import audio,offsets,probe
d,y=map(Path,sys.argv[1:3]);tag=sys.argv[3]
sys.path.insert(0,str(y/'extracted'))
from graphics import Graphics,composite
from films_e1 import Film
w=y.parent/'R5.4E.1'
for name in ['score.csv','looks.json','graphics.py','stage.frag','maps.json','integrated.npz','bounce.npz','directions.npz']:
    assert (y/'extracted'/name).read_bytes()==(w/'extracted'/name).read_bytes()
q=np.loadtxt(y/'extracted/score.csv',delimiter=',')
plate=np.load(y/(tag+'-plates.npy'),'r')
alpha=np.load(w/'G30-plates.npy','r')
assert len(plate)==len(q)==575
g=Graphics()
name='Bentham-'+tag+'-G30-MG-B'
film=Film(d,y,name)
for i,rgba in enumerate(plate):
    assert np.array_equal(alpha[i,:,:,3],rgba[:,:,3])
    bg=g.render('B',q[i])
    result=composite(bg,rgba)
    assert cv.norm(cv.absdiff(result,cv.cvtColor(rgba,cv.COLOR_RGBA2BGR)),cv.NORM_INF,
                   (rgba[:,:,3]==255).view('u1'))==0.
    film.put(result)
film.close()
p=y/'review'/(name+'.mp4')
ts=probe(p)
pts=np.array([float(f['best_effort_timestamp_time']) for f in ts['frames']])
assert len(pts)==575 and np.max(abs(pts-np.arange(575)/30))<1e-6
ref=audio(d/'waw 2.wav')
lag=offsets(audio(p),ref)
assert len(ref)==919488 and len(lag)==7 and all(t==0 and c>.97 for _,t,c in lag)
cap=cv.VideoCapture(str(p),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
stills=[]
for i in range(1,576):
    ok,img=cap.read()
    assert ok
    if i in [1,16,61,70,77,110,194,202,209,240,319,327,334,343,350,351,352,446,452,458,464,490,503,575]:
        stills.append(cv.resize(img,(135,240),interpolation=cv.INTER_AREA))
assert not cap.read()[0]
cv.imwrite(str(y/'movie.jpg'),np.vstack([np.hstack(stills[i:i+6]) for i in range(0,24,6)]))
info=dict(look=tag,decoded=len(pts),audio=lag,video=ts['streams'][0],alpha_difference=0,opaque_overlap=0)
(y/'movie.json').write_text(json.dumps(info,indent=2))
print(info)
