"""Assemble portable, synchronized review films from a common diagnostic camera plate."""
import cv2 as cv,numpy as np,json,subprocess,sys
from pathlib import Path
from design import frame,configuration
cv.setNumThreads(1)
class Film:
    def __init__(self,path,w,h,fps=30,music=None):
        args=['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','bgr24','-s',f'{w}x{h}','-r',str(fps),'-i','-']
        if music:args+=['-i',str(music),'-af','aresample=48000,apad,atrim=end_sample=920000','-c:a','aac','-b:a','160k']
        self.pipe=subprocess.Popen(args+['-filter_threads','1','-pix_fmt','yuv420p','-c:v','libx264','-preset','veryfast','-crf','18','-threads','1','-movflags','+faststart',str(path)],stdin=subprocess.PIPE)
        self.shape=(h,w,3)
    def put(self,a):
        assert a.shape==self.shape
        self.pipe.stdin.write(a.tobytes())
    def end(self):
        self.pipe.stdin.close()
        assert self.pipe.wait()==0
def title(a,text):
    out=cv.copyMakeBorder(a,32,0,0,0,cv.BORDER_CONSTANT,value=(49,34,33))
    cv.putText(out,text,(13,22),cv.FONT_HERSHEY_SIMPLEX,.55,(255,248,249),1,cv.LINE_AA)
    return out
def stack(p):
    return np.vstack([np.hstack(p[:2]),np.hstack(p[2:])])
def composite(c,t,key,f,src,W,H):
    cols=[tuple(bytes.fromhex(v[1:])[::-1]) for v in c['palette']]
    bg,fg=frame(c,t,key,f)
    a=np.zeros((H,W,3),np.uint8)
    def draw(shapes):
        for _,j,pts in shapes:
            cv.fillConvexPoly(a,np.rint(np.array(pts)*[W,H]*16).astype('i'),cols[j],cv.LINE_AA,4)
    draw(bg)
    cx,cy,span=t['camera'][key][f-1]
    k=src.shape[0]/1.84;step=k*span/H
    m=np.array([[step,0,src.shape[1]/2+cx*k-step*W/2],[0,step,src.shape[0]/2-cy*k-step*H/2]])
    px=cv.warpAffine(src,m,(W,H),flags=cv.WARP_INVERSE_MAP|cv.INTER_LINEAR)
    cv.copyTo(px[:,:,:3],px[:,:,3],a)
    draw(fg)
    return a
def movies(w,out):
    c=configuration();t=json.loads((w/'timeline.json').read_text());music=w/'waw 2.wav'
    films={tag:Film(out/f'Edit-{tag}.mp4',432,768,music=music)for tag in c['edits']}
    grid=Film(out/'Sync.mp4',576,1088,music=music)
    for f in range(1,576):
        src=cv.imread(str(w/f'images/D/gate/{f:04}.webp'),-1)
        panels=[]
        for tag,player in films.items():
            a=composite(c,t,tag,f,src,432,768)
            player.put(a)
            panels.append(title(cv.resize(a,(288,512),interpolation=cv.INTER_AREA),tag))
        grid.put(stack(panels))
    for v in [grid,*films.values()]:v.end()
if __name__=='__main__':movies(*map(Path,sys.argv[1:]))
