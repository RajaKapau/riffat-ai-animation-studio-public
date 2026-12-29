"""CPU review of actual Blender captures, with locked native CU2 matrices."""
import sys,json,subprocess
from pathlib import Path
import numpy as np,cv2 as cv
from stage import palette
from direction import project
from retime import mapping
from timing import offsets,audio,probe

d,w=map(Path,sys.argv[1:3]);mode=sys.argv[3]
sys.argv=['render',str(d.parent/'c1'),str(d.parent/'c'),'library']
import render as r
r.colors[0]=tuple(bytes.fromhex(palette[0])[::-1])
cam=np.load(d/'Release-native.npz')['cams']
wav=d/'waw 2.wav'
music=audio(wav)
src=np.load(d/'Release.npy','r')
ids=np.load(d/'surface.npz')['ids']
maps=json.loads((w/'maps.json').read_text())
frames=[61,70,76,81,195,200,204,209,218,319,326,331,337,344,350,452,457,463,469,476]
ink=(47,30,34)


class Video:
    def __init__(self,name,width,height):
        self.path=w/(name+'.mp4')
        self.pipe=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24',
            '-s',f'{width}x{height}','-framerate','30','-i','-','-i',str(wav),'-map','0:v','-map','1:a',
            '-c:a','aac','-b:a','192k','-filter_threads','1','-c:v','libx264','-pix_fmt','yuv420p',
            '-preset','veryfast','-crf','16','-threads','1','-movflags','+faststart',str(self.path)],stdin=subprocess.PIPE)
    def put(self,img):
        self.pipe.stdin.write(img.tobytes())
    def close(self):
        self.pipe.stdin.close()
        assert self.pipe.wait()==0
        info=probe(self.path)
        assert np.allclose([float(f['best_effort_timestamp_time']) for f in info['frames']],np.arange(575)/30,atol=1e-6)
        cap=cv.VideoCapture(str(self.path),cv.CAP_FFMPEG,[cv.CAP_PROP_N_THREADS,1])
        samples=[]
        for i in range(1,576):
            ok,img=cap.read()
            assert ok
            if i in frames:
                samples.append(cv.resize(img,(128,228),interpolation=cv.INTER_AREA) if mode=='turn' else cv.resize(img,(486,432),interpolation=cv.INTER_AREA))
        assert not cap.read()[0]
        cap.release()
        lag=offsets(audio(self.path),music)
        assert len(lag)==7 and all(v==0 and c>.97 for _,v,c in lag)
        self.path.with_suffix('.json').write_text(json.dumps(dict(decoded=575,offsets=lag,video=info['streams'][0]),indent=2))
        if mode=='turn':
            cv.imwrite(str(self.path.with_suffix('.jpg')),np.vstack([np.hstack(samples[i:i+5]) for i in range(0,20,5)]))
        else:
            cv.imwrite(str(self.path.with_suffix('.jpg')),np.vstack([np.hstack(samples[i:i+2]) for i in (0,6,14)]))
        print(self.path.name,'decoded and synced',flush=True)


def label(text,h,color=(243,234,213)):
    panel=np.full((h,360,3),ink,np.uint8)
    cv.putText(panel,text,(15,h//2+6),cv.FONT_HERSHEY_SIMPLEX,.53,color,1,cv.LINE_AA)
    return panel


if mode=='turn':
    films=[Video(name,360,640) for name in ('A-075','B-100','C-150')]
    meshes=[np.load(w/(k+'.npy'),'r') for k in 'ABC']
    t=np.arange(1,576)
    use=np.any([mapping(t,maps[k])!=t for k in 'ABC'],axis=0)
    for i,c in enumerate(cam):
        ref=r.draw(src[i],i,c) if not use[i] else None
        for v,x in zip(films,meshes):
            v.put(r.draw(x[i],i,c) if use[i] else ref)
        if i%100==0:print(i,flush=True)
    for v in films:v.close()
else:
    film=Video('D3B-Elastic',1080,960)
    meshes=[src]+[np.load(w/(k+'.npy'),'r') for k in 'EF']
    for i,c in enumerate(cam):
        u=project(src[i,ids].mean(0)[None],c)[0]
        cx,cy=np.clip([180+640*u[0],320-640*u[1]],[90,60],[270,580]).astype(int)
        panels=[]
        for title,x in zip(['D2   /   Surface D','E   /   Damped','F   /   Responsive'],meshes):
            pic=r.draw(x[i],i,c)
            zoom=cv.resize(pic[cy-60:cy+60,cx-90:cx+90],(360,240),interpolation=cv.INTER_CUBIC)
            peak=np.linalg.norm(x[i,ids]-src[i,ids],axis=1).max()*1000
            panels.append(np.vstack([label(title,44),pic,label(f'F{i+1:03}    2x    peak vs D2   {peak:.1f} mm',36,(206,229,163)),zoom]))
        film.put(np.hstack(panels))
        if i%100==0:print(i,flush=True)
    film.close()
